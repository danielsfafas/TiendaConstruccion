from dotenv import load_dotenv
from pathlib import Path

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

import json
import os
import logging
import uuid
import bcrypt
import jwt
from datetime import datetime, timezone, timedelta
from typing import List, Optional
from zoneinfo import ZoneInfo

from fastapi import FastAPI, APIRouter, HTTPException, Depends, Request, Query, Response, UploadFile, File, Form
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import ReturnDocument
from pydantic import BaseModel, Field, EmailStr


# ---------- DB ----------
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]


# ---------- App ----------
app = FastAPI(title="Ferretería Lozmar API")
api_router = APIRouter(prefix="/api")

logging.basicConfig(level=logging.INFO,
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("lozmar")
MEXICO_CITY_TZ = ZoneInfo("America/Mexico_City")
MONEY_EPSILON = 0.009
ALLOWED_STORE_THEMES = {
    "sky_blue",
    "deep_blue",
    "blue_amber",
    "blue_graphite",
    "blue_white",
    "blue_mint",
    "sunset_cyan",
}


# ---------- Auth helpers ----------
JWT_ALGORITHM = "HS256"


def get_jwt_secret() -> str:
    return os.environ["JWT_SECRET"]


def hash_password(password: str) -> str:
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))


def create_access_token(user_id: str, email: str, session_id: str) -> str:
    payload = {
        "sub": user_id,
        "email": email,
        "type": "access",
        "sid": session_id,
        "exp": datetime.now(timezone.utc) + timedelta(hours=8),
    }
    return jwt.encode(payload, get_jwt_secret(), algorithm=JWT_ALGORITHM)


def _extract_token(request: Request) -> Optional[str]:
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        return auth_header[7:]
    return request.cookies.get("access_token")


async def get_current_admin(request: Request) -> dict:
    token = _extract_token(request)
    if not token:
        raise HTTPException(status_code=401, detail="No autenticado")
    try:
        payload = jwt.decode(token, get_jwt_secret(), algorithms=[JWT_ALGORITHM])
        if payload.get("type") != "access":
            raise HTTPException(status_code=401, detail="Tipo de token inválido")
        user = await db.users.find_one({"id": payload["sub"]}, {"_id": 0, "password_hash": 0})
        if not user or user.get("role") not in ("admin", "superadmin"):
            raise HTTPException(status_code=403, detail="Permiso denegado")
        token_sid = payload.get("sid")
        active_sid = user.get("active_session_id")
        if not token_sid or not active_sid or token_sid != active_sid:
            raise HTTPException(
                status_code=401,
                detail="Sesión cerrada: se inició sesión en otro equipo o navegador",
            )
        return user
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expirado")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Token inválido")


async def get_current_superadmin(request: Request) -> dict:
    user = await get_current_admin(request)
    if user.get("role") != "superadmin":
        raise HTTPException(status_code=403, detail="Solo el superadministrador puede realizar esta acción")
    return user


# ---------- Models ----------
class LoginInput(BaseModel):
    email: EmailStr
    password: str


class CategoryIn(BaseModel):
    name: str
    description: Optional[str] = ""
    image: Optional[str] = ""  # base64 or url
    parent_id: Optional[str] = None
    order: Optional[int] = 0


class CategoryOut(CategoryIn):
    id: str
    slug: str
    created_at: str


class ProductIn(BaseModel):
    name: str
    description: Optional[str] = ""
    price: float
    stock: int = 0
    category_id: Optional[str] = None
    images: List[str] = Field(default_factory=list)  # base64 strings or urls
    specifications: dict = Field(default_factory=dict)
    sku: Optional[str] = ""
    brand: Optional[str] = ""
    featured: bool = False


class ProductOut(ProductIn):
    id: str
    created_at: str
    updated_at: str


class ReorderInput(BaseModel):
    ids: List[str]


class SaleItemIn(BaseModel):
    product_id: str
    qty: int = Field(ge=1)


class SaleCreateIn(BaseModel):
    items: List[SaleItemIn]
    amount_received: float = Field(ge=0)


class SessionOpenIn(BaseModel):
    opening_float: float = Field(ge=0, default=0)


class SessionDeductionIn(BaseModel):
    concept: str = Field(min_length=1, max_length=120)
    amount: float = Field(ge=0)


class SessionCloseIn(BaseModel):
    closing_cash_counted: float = Field(ge=0)
    notes: Optional[str] = ""
    deductions: List[SessionDeductionIn] = Field(default_factory=list)


class SettingsIn(BaseModel):
    business_name: Optional[str] = "Ferretería Lozmar"
    tagline: Optional[str] = ""
    phone: Optional[str] = ""
    whatsapp: Optional[str] = ""
    email: Optional[str] = ""
    address: Optional[str] = ""
    city: Optional[str] = ""
    map_url: Optional[str] = ""
    facebook: Optional[str] = ""
    instagram: Optional[str] = ""
    hours: List[dict] = Field(default_factory=list)  # [{day, time}]
    about: Optional[str] = ""
    # Ticket térmico (80mm ESC/POS vía impresión del navegador)
    ticket_owner_name: Optional[str] = ""
    ticket_rfc: Optional[str] = ""
    ticket_address: Optional[str] = ""
    ticket_phones: Optional[str] = ""
    ticket_register_name: Optional[str] = "Caja 1"
    ticket_cashier_default: Optional[str] = "Predeterminado"
    ticket_customer_default: Optional[str] = "PUBLICO EN GENERAL"
    ticket_seller_default: Optional[str] = "(Predeterminado)"
    ticket_unit_default: Optional[str] = "Pza"
    ticket_prefix: Optional[str] = "A"
    ticket_number_width: Optional[int] = 8
    ticket_footer_returns: Optional[str] = (
        "-- SE ACEPTAN DEVOLUCIONES UNICAMENTE EL DIA DE SU COMPRA --"
    )
    ticket_footer_thanks: Optional[str] = "¡GRACIAS POR SU PREFERENCIA!"
    ticket_auto_print: Optional[bool] = True
    ticket_paper_width_mm: Optional[int] = 80
    ticket_logo: Optional[str] = ""  # data URL o URL https
    ticket_logo_height_px: Optional[int] = 72
    # Página de inicio
    home_highlights: List[dict] = Field(default_factory=list)  # [{icon, title, description}]
    home_stats: List[dict] = Field(default_factory=list)  # [{value, label}]
    home_marquee_brands: List[str] = Field(default_factory=list)
    home_hero_badge: Optional[str] = "Desde 1992"
    home_hero_line1: Optional[str] = "Construye"
    home_hero_line2_prefix: Optional[str] = "con"
    home_hero_line2_highlight: Optional[str] = "poder"
    home_hero_line3: Optional[str] = "Sin compromiso."
    home_hero_subtitle: Optional[str] = ""
    home_hero_cta_primary_label: Optional[str] = "Ver Catálogo"
    home_hero_cta_primary_url: Optional[str] = "/productos"
    home_hero_cta_secondary_label: Optional[str] = "Destacados"
    home_hero_cta_secondary_url: Optional[str] = "/productos?featured=1"
    home_hero_image_url: Optional[str] = ""
    home_hero_image_alt: Optional[str] = "Trabajador de construcción"
    home_hero_card_label: Optional[str] = "Marca destacada"
    home_hero_card_text: Optional[str] = "Truper · DeWalt"
    store_theme_id: Optional[str] = "sky_blue"


# ---------- Utils ----------
def slugify(text: str) -> str:
    import re
    text = text.lower().strip()
    text = re.sub(r"[áä]", "a", text)
    text = re.sub(r"[éë]", "e", text)
    text = re.sub(r"[íï]", "i", text)
    text = re.sub(r"[óö]", "o", text)
    text = re.sub(r"[úü]", "u", text)
    text = re.sub(r"[ñ]", "n", text)
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")


def now_iso() -> str:
    return datetime.now(MEXICO_CITY_TZ).isoformat()


def mexico_day_start_iso() -> str:
    now = datetime.now(MEXICO_CITY_TZ)
    return now.replace(hour=0, minute=0, second=0, microsecond=0).isoformat()


# ---------- Auth Endpoints ----------
@api_router.post("/auth/login")
async def login(payload: LoginInput, response: Response):
    email = payload.email.lower().strip()
    user = await db.users.find_one({"email": email})
    if not user or not verify_password(payload.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Credenciales inválidas")
    session_id = str(uuid.uuid4())
    await db.users.update_one(
        {"id": user["id"]},
        {"$set": {"active_session_id": session_id, "session_started_at": now_iso()}},
    )
    token = create_access_token(user["id"], user["email"], session_id)
    secure_cookie = os.environ.get("COOKIE_SECURE", "true").lower() == "true"
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        secure=secure_cookie,
        samesite="lax",
        max_age=60 * 60 * 8,
        path="/",
    )
    return {
        "user": {
            "id": user["id"],
            "email": user["email"],
            "name": user.get("name", "Admin"),
            "role": user.get("role", "admin"),
        },
    }


@api_router.get("/auth/me")
async def me(admin=Depends(get_current_admin)):
    return admin


@api_router.post("/auth/logout")
async def logout(request: Request, response: Response):
    token = _extract_token(request)
    if token:
        try:
            payload = jwt.decode(token, get_jwt_secret(), algorithms=[JWT_ALGORITHM])
            if payload.get("sub"):
                await db.users.update_one(
                    {"id": payload["sub"]},
                    {"$unset": {"active_session_id": "", "session_started_at": ""}},
                )
        except jwt.InvalidTokenError:
            pass
    response.delete_cookie(key="access_token", path="/")
    return {"ok": True}


# ---------- Category Endpoints ----------
@api_router.get("/categories")
async def list_categories():
    items = await db.categories.find({}, {"_id": 0}).sort("order", 1).to_list(1000)
    return items


@api_router.get("/categories/{slug}")
async def get_category(slug: str):
    item = await db.categories.find_one({"slug": slug}, {"_id": 0})
    if not item:
        raise HTTPException(status_code=404, detail="Categoría no encontrada")
    return item


@api_router.post("/categories")
async def create_category(payload: CategoryIn, admin=Depends(get_current_admin)):
    cid = str(uuid.uuid4())
    base_slug = slugify(payload.name)
    slug = base_slug
    n = 1
    while await db.categories.find_one({"slug": slug}):
        n += 1
        slug = f"{base_slug}-{n}"
    doc = {
        "id": cid,
        "slug": slug,
        "name": payload.name,
        "description": payload.description or "",
        "image": payload.image or "",
        "parent_id": payload.parent_id,
        "order": payload.order or 0,
        "created_at": now_iso(),
    }
    await db.categories.insert_one(doc)
    doc.pop("_id", None)
    return doc


@api_router.put("/categories/{cid}")
async def update_category(cid: str, payload: CategoryIn, admin=Depends(get_current_admin)):
    existing = await db.categories.find_one({"id": cid})
    if not existing:
        raise HTTPException(status_code=404, detail="Categoría no encontrada")
    update = payload.model_dump()
    await db.categories.update_one({"id": cid}, {"$set": update})
    item = await db.categories.find_one({"id": cid}, {"_id": 0})
    return item


@api_router.delete("/categories/{cid}")
async def delete_category(cid: str, admin=Depends(get_current_admin)):
    res = await db.categories.delete_one({"id": cid})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Categoría no encontrada")
    # un-link products
    await db.products.update_many({"category_id": cid}, {"$set": {"category_id": None}})
    return {"ok": True}


@api_router.post("/categories/reorder")
async def reorder_categories(payload: ReorderInput, admin=Depends(get_current_admin)):
    for idx, cid in enumerate(payload.ids):
        await db.categories.update_one({"id": cid}, {"$set": {"order": idx}})
    return {"ok": True}


# ---------- Product Endpoints ----------
@api_router.get("/products")
async def list_products(
    q: Optional[str] = None,
    category_id: Optional[str] = None,
    category_slug: Optional[str] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    in_stock: Optional[bool] = None,
    featured: Optional[bool] = None,
    sort: Optional[str] = "newest",
    limit: int = Query(default=50, le=200),
    skip: int = 0,
):
    query: dict = {}
    if category_id:
        query["category_id"] = category_id
    if category_slug:
        cat = await db.categories.find_one({"slug": category_slug}, {"_id": 0, "id": 1})
        if cat:
            query["category_id"] = cat["id"]
        else:
            return {"items": [], "total": 0}
    if q:
        query["$or"] = [
            {"name": {"$regex": q, "$options": "i"}},
            {"description": {"$regex": q, "$options": "i"}},
            {"brand": {"$regex": q, "$options": "i"}},
            {"sku": {"$regex": q, "$options": "i"}},
        ]
    price_q = {}
    if min_price is not None:
        price_q["$gte"] = min_price
    if max_price is not None:
        price_q["$lte"] = max_price
    if price_q:
        query["price"] = price_q
    if in_stock:
        query["stock"] = {"$gt": 0}
    if featured:
        query["featured"] = True

    sort_map = {
        "newest": [("created_at", -1)],
        "price_asc": [("price", 1)],
        "price_desc": [("price", -1)],
        "name": [("name", 1)],
    }
    sort_spec = sort_map.get(sort, [("created_at", -1)])

    total = await db.products.count_documents(query)
    cursor = db.products.find(query, {"_id": 0}).sort(sort_spec).skip(skip).limit(limit)
    items = await cursor.to_list(limit)
    return {"items": items, "total": total}


@api_router.get("/products/{pid}")
async def get_product(pid: str):
    item = await db.products.find_one({"id": pid}, {"_id": 0})
    if not item:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    return item


@api_router.post("/products")
async def create_product(payload: ProductIn, admin=Depends(get_current_admin)):
    pid = str(uuid.uuid4())
    doc = payload.model_dump()
    doc.update({
        "id": pid,
        "created_at": now_iso(),
        "updated_at": now_iso(),
    })
    await db.products.insert_one(doc)
    doc.pop("_id", None)
    return doc


@api_router.put("/products/{pid}")
async def update_product(pid: str, payload: ProductIn, admin=Depends(get_current_admin)):
    existing = await db.products.find_one({"id": pid})
    if not existing:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    update = payload.model_dump()
    update["updated_at"] = now_iso()
    await db.products.update_one({"id": pid}, {"$set": update})
    item = await db.products.find_one({"id": pid}, {"_id": 0})
    return item


@api_router.delete("/products/{pid}")
async def delete_product(pid: str, admin=Depends(get_current_admin)):
    res = await db.products.delete_one({"id": pid})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    return {"ok": True}


@api_router.post("/products/import/delfino")
async def import_delfino_products(
    file: UploadFile = File(..., description="JSON exportado del ERP DELFINO"),
    mode: str = Form("replace", description="replace = borrar catálogo e importar; update = upsert por SKU"),
    admin=Depends(get_current_admin),
):
    """Importa catálogo desde productos.json (formato DELFINO: CODIGO, NOMBRE, PRECIO 1, etc.)."""
    from lib.delfino_import import import_delfino_catalog, parse_delfino_json

    if mode not in ("replace", "update"):
        raise HTTPException(status_code=400, detail="mode debe ser 'replace' o 'update'")
    if not file.filename or not file.filename.lower().endswith(".json"):
        raise HTTPException(status_code=400, detail="Sube un archivo .json")

    raw = await file.read()
    if len(raw) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Archivo demasiado grande (máx. 10 MB)")

    try:
        rows = parse_delfino_json(raw)
    except json.JSONDecodeError as e:
        raise HTTPException(status_code=400, detail=f"JSON inválido: {e}") from e
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

    try:
        result = await import_delfino_catalog(db, rows, mode)
    except Exception as e:
        logger.exception("Error importando DELFINO")
        raise HTTPException(status_code=500, detail=f"Error al importar: {e}") from e

    logger.info(
        "Import DELFINO por %s: mode=%s rows=%s total=%s",
        admin["email"],
        mode,
        result["rows_in_file"],
        result["total_in_db"],
    )
    return result


# ---------- Admin Stats ----------
@api_router.get("/admin/stats")
async def admin_stats(admin=Depends(get_current_admin)):
    total_products = await db.products.count_documents({})
    total_categories = await db.categories.count_documents({})
    low_stock = await db.products.count_documents({"stock": {"$lte": 5, "$gt": 0}})
    out_of_stock = await db.products.count_documents({"stock": 0})
    featured_count = await db.products.count_documents({"featured": True})

    pipeline = [
        {"$group": {"_id": None, "total": {"$sum": {"$multiply": ["$price", "$stock"]}}}}
    ]
    agg = await db.products.aggregate(pipeline).to_list(1)
    inventory_value = float(agg[0]["total"]) if agg else 0.0

    # by category
    pipeline2 = [
        {"$group": {"_id": "$category_id", "count": {"$sum": 1}}},
    ]
    by_cat = await db.products.aggregate(pipeline2).to_list(1000)
    cat_lookup = {c["id"]: c["name"] for c in await db.categories.find({}, {"_id": 0, "id": 1, "name": 1}).to_list(1000)}
    by_category = [
        {"category": cat_lookup.get(row["_id"], "Sin categoría"), "count": row["count"]}
        for row in by_cat
    ]

    recent = await db.products.find({}, {"_id": 0}).sort("created_at", -1).limit(5).to_list(5)

    today_start = mexico_day_start_iso()
    sales_today = await db.sales.count_documents({"created_at": {"$gte": today_start}})
    sales_today_agg = await db.sales.aggregate([
        {"$match": {"created_at": {"$gte": today_start}}},
        {"$group": {"_id": None, "total": {"$sum": "$total"}}},
    ]).to_list(1)
    sales_today_total = float(sales_today_agg[0]["total"]) if sales_today_agg else 0.0
    open_session = await db.cash_sessions.find_one({"status": "open"}, {"_id": 0})

    return {
        "total_products": total_products,
        "total_categories": total_categories,
        "low_stock": low_stock,
        "out_of_stock": out_of_stock,
        "featured": featured_count,
        "inventory_value": inventory_value,
        "by_category": by_category,
        "recent_products": recent,
        "sales_today_count": sales_today,
        "sales_today_total": sales_today_total,
        "cash_session_open": open_session is not None,
        "open_session_id": open_session["id"] if open_session else None,
    }


# ---------- POS ----------
async def _get_open_session():
    return await db.cash_sessions.find_one({"status": "open"}, {"_id": 0})


@api_router.get("/pos/session/current")
async def pos_session_current(admin=Depends(get_current_admin)):
    session = await _get_open_session()
    if not session:
        raise HTTPException(status_code=404, detail="No hay turno de caja abierto")
    return session


@api_router.post("/pos/session/open")
async def pos_session_open(payload: SessionOpenIn, admin=Depends(get_current_admin)):
    existing = await _get_open_session()
    if existing:
        raise HTTPException(status_code=400, detail="Ya hay un turno abierto. Ciérralo antes de abrir otro.")
    doc = {
        "id": str(uuid.uuid4()),
        "opened_at": now_iso(),
        "closed_at": None,
        "opened_by": admin["email"],
        "opening_float": float(payload.opening_float),
        "status": "open",
        "closing_cash_counted": None,
        "expected_cash": None,
        "expected_cash_adjusted": None,
        "deductions": [],
        "deductions_total": 0,
        "cash_difference": None,
        "notes": "",
    }
    await db.cash_sessions.insert_one(doc)
    doc.pop("_id", None)
    return doc


@api_router.post("/pos/session/close")
async def pos_session_close(payload: SessionCloseIn, admin=Depends(get_current_admin)):
    session = await _get_open_session()
    if not session:
        raise HTTPException(status_code=404, detail="No hay turno abierto")
    summary = await _session_summary(session["id"])
    expected = summary["expected_cash"]
    deductions = [
        {
            "concept": d.concept.strip(),
            "amount": round(float(d.amount), 2),
        }
        for d in (payload.deductions or [])
        if d.concept.strip() and float(d.amount) > 0
    ]
    deductions_total = round(sum(d["amount"] for d in deductions), 2)
    adjusted_expected = round(expected - deductions_total, 2)
    counted = float(payload.closing_cash_counted)
    diff = round(counted - adjusted_expected, 2)
    if abs(diff) > MONEY_EPSILON:
        raise HTTPException(
            status_code=400,
            detail=(
                "No se puede cerrar turno: la diferencia debe ser 0. "
                f"Actual: {diff:.2f}"
            ),
        )
    diff = 0.0
    closed_at = now_iso()
    await db.cash_sessions.update_one(
        {"id": session["id"]},
        {"$set": {
            "status": "closed",
            "closed_at": closed_at,
            "closing_cash_counted": counted,
            "expected_cash": expected,
            "expected_cash_adjusted": adjusted_expected,
            "deductions": deductions,
            "deductions_total": deductions_total,
            "cash_difference": diff,
            "notes": payload.notes or "",
        }},
    )
    out = await db.cash_sessions.find_one({"id": session["id"]}, {"_id": 0})
    out["summary"] = summary
    return out


async def _session_summary(session_id: str) -> dict:
    session = await db.cash_sessions.find_one({"id": session_id}, {"_id": 0})
    if not session:
        raise HTTPException(status_code=404, detail="Turno no encontrado")
    sales = await db.sales.find({"session_id": session_id}, {"_id": 0}).sort("created_at", -1).to_list(500)
    sales_total = sum(float(s.get("total", 0)) for s in sales)
    opening = float(session.get("opening_float", 0))
    expected = round(opening + sales_total, 2)
    deductions = session.get("deductions") or []
    deductions_total = round(float(session.get("deductions_total", 0)), 2)
    expected_adjusted_raw = session.get("expected_cash_adjusted")
    expected_adjusted = round(float(expected if expected_adjusted_raw is None else expected_adjusted_raw), 2)
    return {
        "session": session,
        "sales": sales,
        "sales_count": len(sales),
        "sales_total": sales_total,
        "opening_float": opening,
        "expected_cash": expected,
        "deductions": deductions,
        "deductions_total": deductions_total,
        "expected_cash_adjusted": expected_adjusted,
    }


@api_router.get("/pos/session/{session_id}/summary")
async def pos_session_summary(session_id: str, admin=Depends(get_current_admin)):
    return await _session_summary(session_id)


@api_router.get("/pos/sessions")
async def pos_sessions_list(limit: int = Query(default=20, le=100), admin=Depends(get_current_admin)):
    items = await db.cash_sessions.find({}, {"_id": 0}).sort("opened_at", -1).limit(limit).to_list(limit)
    return items


async def _restore_stock_from_sales(sales: list) -> dict:
    """Suma cantidades vendidas y devuelve stock a cada producto."""
    qty_by_product: dict[str, int] = {}
    for sale in sales:
        for item in sale.get("items") or []:
            pid = item.get("product_id")
            if not pid:
                continue
            qty_by_product[pid] = qty_by_product.get(pid, 0) + int(item.get("qty") or 0)

    restored: dict[str, int] = {}
    for pid, qty in qty_by_product.items():
        if qty <= 0:
            continue
        prod = await db.products.find_one({"id": pid}, {"_id": 0, "stock": 1})
        if not prod:
            continue
        new_stock = int(prod.get("stock", 0)) + qty
        await db.products.update_one(
            {"id": pid},
            {"$set": {"stock": new_stock, "updated_at": now_iso()}},
        )
        restored[pid] = qty
    return restored


@api_router.delete("/pos/session/{session_id}")
async def pos_session_delete(session_id: str, _superadmin=Depends(get_current_superadmin)):
    """Elimina un turno de caja, sus ventas y restaura el stock (solo superadmin)."""
    session = await db.cash_sessions.find_one({"id": session_id}, {"_id": 0})
    if not session:
        raise HTTPException(status_code=404, detail="Turno no encontrado")

    sales = await db.sales.find({"session_id": session_id}, {"_id": 0}).to_list(1000)
    restored = await _restore_stock_from_sales(sales)
    await db.sales.delete_many({"session_id": session_id})
    await db.cash_sessions.delete_one({"id": session_id})

    return {
        "deleted": True,
        "session_id": session_id,
        "sales_removed": len(sales),
        "products_restored": len(restored),
        "stock_restored": restored,
    }


@api_router.get("/pos/sales")
async def pos_sales_list(
    session_id: Optional[str] = None,
    ticket: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    limit: int = Query(default=50, le=200),
    admin=Depends(get_current_admin),
):
    """
    Lista ventas para reimpresión / reportes rápidos.

    - Puede filtrarse por sesión.
    - Puede buscarse por folio (`ticket` contiene).
    - Puede acotarse por rango de fechas ISO (created_at).
    """
    query: dict = {}
    if session_id:
        query["session_id"] = session_id
    if ticket:
        query["ticket_number"] = {"$regex": ticket, "$options": "i"}
    created_q: dict = {}
    if from_date:
        created_q["$gte"] = from_date
    if to_date:
        created_q["$lte"] = to_date
    if created_q:
        query["created_at"] = created_q
    cursor = db.sales.find(query, {"_id": 0}).sort("created_at", -1).limit(limit)
    items = await cursor.to_list(limit)
    return items


@api_router.get("/pos/sales/{sale_id}")
async def pos_sale_detail(sale_id: str, admin=Depends(get_current_admin)):
    item = await db.sales.find_one({"id": sale_id}, {"_id": 0})
    if not item:
        raise HTTPException(status_code=404, detail="Venta no encontrada")
    return item


@api_router.post("/pos/sales")
async def pos_create_sale(payload: SaleCreateIn, admin=Depends(get_current_admin)):
    session = await _get_open_session()
    if not session:
        raise HTTPException(status_code=400, detail="Abre un turno de caja antes de vender")
    if not payload.items:
        raise HTTPException(status_code=400, detail="El ticket está vacío")

    line_items = []
    subtotal = 0.0
    stock_updates = []

    for item in payload.items:
        prod = await db.products.find_one({"id": item.product_id}, {"_id": 0})
        if not prod:
            raise HTTPException(status_code=404, detail=f"Producto no encontrado: {item.product_id}")
        qty = int(item.qty)
        stock = int(prod.get("stock", 0))
        if stock > 0 and stock < qty:
            raise HTTPException(
                status_code=400,
                detail=f"Stock insuficiente para «{prod['name']}» (disponible: {stock}, pedido: {qty})",
            )
        unit = float(prod["price"])
        line_total = round(unit * qty, 2)
        subtotal += line_total
        line_items.append({
            "product_id": prod["id"],
            "sku": prod.get("sku", ""),
            "name": prod["name"],
            "unit_price": unit,
            "qty": qty,
            "unit": prod.get("specifications", {}).get("unit") or "",
            "line_total": line_total,
        })
        stock_updates.append((prod["id"], stock - qty))

    subtotal = round(subtotal, 2)
    total = subtotal
    received = float(payload.amount_received)
    if received < total:
        raise HTTPException(status_code=400, detail="El efectivo recibido es menor al total")
    change = round(received - total, 2)
    ticket_number = await _next_ticket_number()
    settings = await _get_merged_settings()
    unit_default = settings.get("ticket_unit_default") or "Pza"
    for li in line_items:
        if not li.get("unit"):
            li["unit"] = unit_default

    sale_id = str(uuid.uuid4())
    sale_doc = {
        "id": sale_id,
        "session_id": session["id"],
        "ticket_number": ticket_number,
        "items": line_items,
        "subtotal": subtotal,
        "total": total,
        "tax": 0,
        "payment_method": "cash",
        "amount_received": received,
        "change_given": change,
        "created_at": now_iso(),
        "created_by": admin["email"],
        "cashier_name": admin.get("name") or settings.get("ticket_cashier_default") or "Predeterminado",
        "register_name": settings.get("ticket_register_name") or "Caja 1",
        "customer_name": settings.get("ticket_customer_default") or "PUBLICO EN GENERAL",
        "seller_name": settings.get("ticket_seller_default") or "(Predeterminado)",
    }

    await db.sales.insert_one(sale_doc)
    for pid, new_stock in stock_updates:
        await db.products.update_one(
            {"id": pid},
            {"$set": {"stock": new_stock, "updated_at": now_iso()}},
        )

    sale_doc.pop("_id", None)
    return sale_doc


# ---------- Settings ----------
DEFAULT_SETTINGS = {
    "business_name": "FERRETERÍA LOZMAR",
    "tagline": "Productos y herramientas profesionales para construcción desde 1992.",
    "phone": "775 109 7547",
    "whatsapp": "5257751097547",
    "email": "ventas@lozmar.com",
    "address": "AV. FELIPE ANGELES 22, COL. PLAZA VIEJA",
    "city": "C.P. 43976 TEPEAPULCO HGO",
    "map_url": "https://maps.google.com/?q=ferreteria+lozmar",
    "facebook": "",
    "instagram": "",
    "hours": [
        {"day": "Lunes a Viernes", "time": "8:00 – 19:00"},
        {"day": "Sábado", "time": "9:00 – 17:00"},
        {"day": "Domingo", "time": "Cerrado"},
    ],
    "about": "Más de 32 años proveyendo herramientas, materiales eléctricos, plomería, pintura y equipo de seguridad a profesionales y aficionados.",
    "ticket_owner_name": "Delfino Lozano Antanasio",
    "ticket_rfc": "LOAD840808J29",
    "ticket_address": "AV. FELIPE ANGELES 22, COL. PLAZA VIEJA C.P. 43976 TEPEAPULCO HGO",
    "ticket_phones": "775 109 7547 | 775 119 3913",
    "ticket_register_name": "Caja 1",
    "ticket_cashier_default": "Predeterminado",
    "ticket_customer_default": "PUBLICO EN GENERAL",
    "ticket_seller_default": "(Predeterminado)",
    "ticket_unit_default": "Pza",
    "ticket_prefix": "A",
    "ticket_number_width": 8,
    "ticket_footer_returns": "-- SE ACEPTAN DEVOLUCIONES UNICAMENTE EL DIA DE SU COMPRA --",
    "ticket_footer_thanks": "¡GRACIAS POR SU PREFERENCIA!",
    "ticket_auto_print": True,
    "ticket_paper_width_mm": 80,
    "ticket_logo": "",
    "ticket_logo_height_px": 72,
    "ticket_counter": 1916,
    "home_highlights": [
        {"icon": "truck", "title": "Envío 48h", "description": "Nacional a toda la república mexicana"},
        {"icon": "shield", "title": "Garantía total", "description": "Productos originales con garantía de fábrica"},
        {"icon": "wrench", "title": "Asesoría técnica", "description": "Expertos para resolver tu proyecto"},
        {"icon": "award", "title": "Mejores precios", "description": "Precios competitivos para profesionales"},
    ],
    "home_stats": [
        {"value": "32+", "label": "Años de experiencia"},
        {"value": "5,000+", "label": "Productos en stock"},
        {"value": "120+", "label": "Marcas disponibles"},
        {"value": "48h", "label": "Envío nacional"},
    ],
    "home_marquee_brands": [
        "Truper", "DeWalt", "Comex", "CEMEX", "Foset", "Bticino", "Condumex", "Deacero", "Cresco",
    ],
    "home_hero_badge": "Desde 1992",
    "home_hero_line1": "Construye",
    "home_hero_line2_prefix": "con",
    "home_hero_line2_highlight": "poder",
    "home_hero_line3": "Sin compromiso.",
    "home_hero_subtitle": (
        "Herramientas, materiales y equipo profesional de las mejores marcas. "
        "Todo lo que tu obra necesita en un solo lugar."
    ),
    "home_hero_cta_primary_label": "Ver Catálogo",
    "home_hero_cta_primary_url": "/productos",
    "home_hero_cta_secondary_label": "Destacados",
    "home_hero_cta_secondary_url": "/productos?featured=1",
    "home_hero_image_url": (
        "https://static.prod-images.emergentagent.com/jobs/29a5b8f3-d19d-49ef-b87c-dbb3b6bf2cd6/"
        "images/12ad44a63e06dc146dea958780ef6bd93423b3c6e17d76cc7fbbcc5861849e2f.png"
    ),
    "home_hero_image_alt": "Trabajador de construcción",
    "home_hero_card_label": "Marca destacada",
    "home_hero_card_text": "Truper · DeWalt",
    "store_theme_id": "sky_blue",
}


async def _get_merged_settings() -> dict:
    s = await db.settings.find_one({"id": "main"}, {"_id": 0})
    out = {**DEFAULT_SETTINGS}
    if s:
        for k, v in s.items():
            if k not in ("id", "_id"):
                out[k] = v
    return out


async def _next_ticket_number() -> str:
    settings = await _get_merged_settings()
    prefix = str(settings.get("ticket_prefix") or "A")
    width = max(4, min(12, int(settings.get("ticket_number_width") or 8)))
    doc = await db.settings.find_one_and_update(
        {"id": "main"},
        {"$inc": {"ticket_counter": 1}},
        upsert=True,
        return_document=ReturnDocument.AFTER,
    )
    counter = int((doc or {}).get("ticket_counter", 1))
    return f"{prefix}{counter:0{width}d}"


def _public_settings(doc: Optional[dict]) -> dict:
    out = {**DEFAULT_SETTINGS}
    if doc:
        for k, v in doc.items():
            if k not in ("id", "_id", "ticket_counter"):
                out[k] = v
    if not out.get("home_highlights"):
        out["home_highlights"] = DEFAULT_SETTINGS["home_highlights"]
    if not out.get("home_stats"):
        out["home_stats"] = DEFAULT_SETTINGS["home_stats"]
    if not out.get("home_marquee_brands"):
        out["home_marquee_brands"] = DEFAULT_SETTINGS["home_marquee_brands"]
    if not out.get("home_hero_image_url"):
        out["home_hero_image_url"] = DEFAULT_SETTINGS["home_hero_image_url"]
    return out


@api_router.get("/settings")
async def get_settings():
    s = await db.settings.find_one({"id": "main"}, {"_id": 0})
    return _public_settings(s)


@api_router.put("/settings")
async def update_settings(payload: SettingsIn, admin=Depends(get_current_admin)):
    current = await _get_merged_settings()
    incoming = payload.model_dump(exclude_unset=True)
    current_theme = current.get("store_theme_id") or "sky_blue"
    requested_theme = incoming.get("store_theme_id", current_theme) or current_theme
    if requested_theme not in ALLOWED_STORE_THEMES:
        raise HTTPException(status_code=400, detail="Tema de tienda inválido")
    if requested_theme != current_theme and admin.get("role") != "superadmin":
        raise HTTPException(status_code=403, detail="Solo el superadministrador puede cambiar el tema de colores")
    data = {**current, **incoming}
    data["id"] = "main"
    data["updated_at"] = now_iso()
    await db.settings.update_one({"id": "main"}, {"$set": data}, upsert=True)
    s = await db.settings.find_one({"id": "main"}, {"_id": 0})
    return _public_settings(s)


@api_router.get("/")
async def root():
    return {"message": "Ferretería Lozmar API", "status": "ok"}


# ---------- Seed ----------
SAMPLE_CATEGORIES = [
    {"name": "Herramientas Manuales", "description": "Martillos, destornilladores, llaves y más para el día a día."},
    {"name": "Herramientas Eléctricas", "description": "Taladros, sierras, esmeriles y herramientas a batería."},
    {"name": "Plomería", "description": "Tuberías, conexiones, válvulas y accesorios para plomería."},
    {"name": "Eléctrico", "description": "Cables, interruptores, contactos y material eléctrico."},
    {"name": "Pintura", "description": "Pinturas, brochas, rodillos y accesorios para pintar."},
    {"name": "Construcción", "description": "Cemento, varilla, block y materiales de obra."},
    {"name": "Seguridad Industrial", "description": "Cascos, guantes, lentes y equipo de protección personal."},
    {"name": "Jardinería", "description": "Tijeras, mangueras, palas y herramientas de jardín."},
]


def _img_data_url_from_unsplash(seed: str) -> str:
    # picsum.photos with deterministic seed (replaces deprecated source.unsplash)
    return f"https://picsum.photos/seed/{seed.replace(',', '-')}/600/600"


# Catálogo DELFINO: importar desde Admin → Productos (subir productos.json) o scripts/import_delfino.py
SAMPLE_PRODUCTS: list = []


async def seed_admin():
    admin_email = os.environ.get("ADMIN_EMAIL", "admin@lozmar.com").lower()
    admin_password = os.environ.get("ADMIN_PASSWORD", "lozmar2026")
    existing = await db.users.find_one({"email": admin_email})
    if existing is None:
        await db.users.insert_one({
            "id": str(uuid.uuid4()),
            "email": admin_email,
            "password_hash": hash_password(admin_password),
            "name": "Administrador",
            "role": "admin",
            "created_at": now_iso(),
        })
        logger.info(f"Admin sembrado: {admin_email}")
    elif not verify_password(admin_password, existing["password_hash"]):
        await db.users.update_one(
            {"email": admin_email},
            {"$set": {"password_hash": hash_password(admin_password)}},
        )
        logger.info("Contraseña de admin actualizada desde .env")


async def seed_superadmin():
    email = os.environ.get("SUPERADMIN_EMAIL", "superadmin@lozmar.com").lower()
    password = os.environ.get("SUPERADMIN_PASSWORD", "lozmar2026!")
    existing = await db.users.find_one({"email": email})
    if existing is None:
        await db.users.insert_one({
            "id": str(uuid.uuid4()),
            "email": email,
            "password_hash": hash_password(password),
            "name": "Super Administrador",
            "role": "superadmin",
            "created_at": now_iso(),
        })
        logger.info(f"Superadmin sembrado: {email}")
    else:
        updates = {"role": "superadmin", "name": existing.get("name") or "Super Administrador"}
        if not verify_password(password, existing["password_hash"]):
            updates["password_hash"] = hash_password(password)
        await db.users.update_one({"email": email}, {"$set": updates})
        logger.info("Superadmin verificado/actualizado")


async def seed_data():
    cat_count = await db.categories.count_documents({})
    if cat_count == 0:
        for idx, c in enumerate(SAMPLE_CATEGORIES):
            await db.categories.insert_one({
                "id": str(uuid.uuid4()),
                "slug": slugify(c["name"]),
                "name": c["name"],
                "description": c["description"],
                "image": _img_data_url_from_unsplash(slugify(c["name"])),
                "parent_id": None,
                "order": idx,
                "created_at": now_iso(),
            })
        logger.info(f"Sembradas {len(SAMPLE_CATEGORIES)} categorías")

    prod_count = await db.products.count_documents({})
    if prod_count == 0:
        cats = await db.categories.find({}, {"_id": 0}).to_list(1000)
        cat_by_name = {c["name"]: c["id"] for c in cats}
        for p in SAMPLE_PRODUCTS:
            await db.products.insert_one({
                "id": str(uuid.uuid4()),
                "name": p["name"],
                "description": f"<p>{p['name']} de la marca <strong>{p['brand']}</strong>. Ideal para uso profesional y proyectos exigentes.</p><ul><li>Calidad garantizada</li><li>Marca reconocida</li><li>Disponibilidad inmediata</li></ul>",
                "price": float(p["price"]),
                "stock": int(p["stock"]),
                "category_id": cat_by_name.get(p["cat"]),
                "images": [_img_data_url_from_unsplash(s) for s in p["imgs"]],
                "specifications": p["specs"],
                "sku": p["sku"],
                "brand": p["brand"],
                "featured": p.get("featured", False),
                "created_at": now_iso(),
                "updated_at": now_iso(),
            })
        logger.info(f"Sembrados {len(SAMPLE_PRODUCTS)} productos")


async def migrate_image_urls():
    """Replace deprecated source.unsplash.com with picsum.photos."""
    async for prod in db.products.find({"images": {"$regex": "source.unsplash.com"}}):
        new_imgs = [
            img.replace("https://source.unsplash.com/featured/600x600/?",
                        "https://picsum.photos/seed/").replace(",", "-") + ("/600/600" if img.startswith("https://source.unsplash.com/") else "")
            if "source.unsplash.com" in img else img
            for img in (prod.get("images") or [])
        ]
        # Simpler: rebuild from seeds
        new_imgs = []
        for img in prod.get("images") or []:
            if "source.unsplash.com" in img:
                seed = img.split("?")[-1].replace(",", "-")
                new_imgs.append(f"https://picsum.photos/seed/{seed}/600/600")
            else:
                new_imgs.append(img)
        await db.products.update_one({"id": prod["id"]}, {"$set": {"images": new_imgs}})

    async for cat in db.categories.find({"image": {"$regex": "source.unsplash.com"}}):
        img = cat.get("image", "")
        seed = img.split("?")[-1].replace(",", "-") if "?" in img else cat["slug"]
        await db.categories.update_one({"id": cat["id"]}, {"$set": {"image": f"https://picsum.photos/seed/{seed}/600/600"}})


async def seed_settings():
    existing = await db.settings.find_one({"id": "main"})
    if not existing:
        doc = {**DEFAULT_SETTINGS, "id": "main", "updated_at": now_iso()}
        await db.settings.insert_one(doc)
        logger.info("Configuración inicial sembrada")


@app.on_event("startup")
async def on_startup():
    await db.users.create_index("email", unique=True)
    await db.products.create_index("name")
    await db.products.create_index("sku")
    await db.products.create_index("category_id")
    await db.cash_sessions.create_index("status")
    await db.sales.create_index("session_id")
    await db.sales.create_index("created_at")
    await db.sales.create_index("ticket_number")
    await db.categories.create_index("slug", unique=True)
    await seed_admin()
    await seed_superadmin()
    await seed_data()
    await seed_settings()
    await migrate_image_urls()


@app.on_event("shutdown")
async def on_shutdown():
    client.close()


# Mount
app.include_router(api_router)
# CORS — credentials require explicit origins (browsers reject "*" + credentials).
_cors_origins = os.environ.get('CORS_ORIGINS', '*').split(',')
_cors_origins = [o.strip() for o in _cors_origins if o.strip()]
_use_credentials = '*' not in _cors_origins
app.add_middleware(
    CORSMiddleware,
    allow_credentials=_use_credentials,
    allow_origins=_cors_origins or ["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
