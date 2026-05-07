from dotenv import load_dotenv
from pathlib import Path

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

import os
import logging
import uuid
import bcrypt
import jwt
from datetime import datetime, timezone, timedelta
from typing import List, Optional

from fastapi import FastAPI, APIRouter, HTTPException, Depends, Request, Query, Response
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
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


# ---------- Auth helpers ----------
JWT_ALGORITHM = "HS256"


def get_jwt_secret() -> str:
    return os.environ["JWT_SECRET"]


def hash_password(password: str) -> str:
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))


def create_access_token(user_id: str, email: str) -> str:
    payload = {
        "sub": user_id,
        "email": email,
        "type": "access",
        "exp": datetime.now(timezone.utc) + timedelta(hours=8),
    }
    return jwt.encode(payload, get_jwt_secret(), algorithm=JWT_ALGORITHM)


async def get_current_admin(request: Request) -> dict:
    auth_header = request.headers.get("Authorization", "")
    token = None
    if auth_header.startswith("Bearer "):
        token = auth_header[7:]
    if not token:
        token = request.cookies.get("access_token")
    if not token:
        raise HTTPException(status_code=401, detail="No autenticado")
    try:
        payload = jwt.decode(token, get_jwt_secret(), algorithms=[JWT_ALGORITHM])
        if payload.get("type") != "access":
            raise HTTPException(status_code=401, detail="Tipo de token inválido")
        user = await db.users.find_one({"id": payload["sub"]}, {"_id": 0, "password_hash": 0})
        if not user or user.get("role") != "admin":
            raise HTTPException(status_code=403, detail="Permiso denegado")
        return user
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expirado")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Token inválido")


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
    return datetime.now(timezone.utc).isoformat()


# ---------- Auth Endpoints ----------
@api_router.post("/auth/login")
async def login(payload: LoginInput, response: Response):
    email = payload.email.lower().strip()
    user = await db.users.find_one({"email": email})
    if not user or not verify_password(payload.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Credenciales inválidas")
    token = create_access_token(user["id"], user["email"])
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
async def logout(response: Response):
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

    return {
        "total_products": total_products,
        "total_categories": total_categories,
        "low_stock": low_stock,
        "out_of_stock": out_of_stock,
        "featured": featured_count,
        "inventory_value": inventory_value,
        "by_category": by_category,
        "recent_products": recent,
    }


# ---------- Settings ----------
DEFAULT_SETTINGS = {
    "business_name": "Ferretería Lozmar",
    "tagline": "Productos y herramientas profesionales para construcción desde 1992.",
    "phone": "800 569 627",
    "whatsapp": "525512345678",
    "email": "ventas@lozmar.com",
    "address": "Av. Industrial 4421, Col. Centro",
    "city": "Ciudad de México, México",
    "map_url": "https://maps.google.com/?q=ferreteria+lozmar",
    "facebook": "",
    "instagram": "",
    "hours": [
        {"day": "Lunes a Viernes", "time": "8:00 – 19:00"},
        {"day": "Sábado", "time": "9:00 – 17:00"},
        {"day": "Domingo", "time": "Cerrado"},
    ],
    "about": "Más de 32 años proveyendo herramientas, materiales eléctricos, plomería, pintura y equipo de seguridad a profesionales y aficionados.",
}


@api_router.get("/settings")
async def get_settings():
    s = await db.settings.find_one({"id": "main"}, {"_id": 0})
    if not s:
        return DEFAULT_SETTINGS
    s.pop("id", None)
    return s


@api_router.put("/settings")
async def update_settings(payload: SettingsIn, admin=Depends(get_current_admin)):
    data = payload.model_dump()
    data["id"] = "main"
    data["updated_at"] = now_iso()
    await db.settings.update_one({"id": "main"}, {"$set": data}, upsert=True)
    out = await db.settings.find_one({"id": "main"}, {"_id": 0})
    out.pop("id", None)
    return out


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


SAMPLE_PRODUCTS = [
    {"name": "Martillo de Uña 16 oz Truper", "cat": "Herramientas Manuales", "price": 189.0, "stock": 42, "brand": "Truper", "sku": "MAR-16T",
     "specs": {"Peso": "16 oz", "Mango": "Madera", "Material": "Acero forjado"}, "imgs": ["martillo,herramienta"]},
    {"name": "Juego de Destornilladores 6 piezas", "cat": "Herramientas Manuales", "price": 245.0, "stock": 28, "brand": "Truper", "sku": "DES-6P",
     "specs": {"Piezas": "6", "Tipo": "Phillips y plano"}, "imgs": ["destornillador,kit"]},
    {"name": "Llave Stillson 14\"", "cat": "Herramientas Manuales", "price": 320.0, "stock": 15, "brand": "Truper", "sku": "STL-14",
     "specs": {"Tamaño": "14 pulgadas", "Material": "Acero al cromo"}, "imgs": ["llave,stillson"]},
    {"name": "Taladro Inalámbrico 20V", "cat": "Herramientas Eléctricas", "price": 2890.0, "stock": 8, "brand": "DeWalt", "sku": "TAL-20V",
     "specs": {"Voltaje": "20V", "Batería": "Litio-ion 2.0Ah", "Velocidades": "2"}, "imgs": ["taladro,drill"], "featured": True},
    {"name": "Sierra Circular 7 1/4\"", "cat": "Herramientas Eléctricas", "price": 2150.0, "stock": 6, "brand": "Truper", "sku": "SIE-714",
     "specs": {"Disco": "7 1/4 pulgadas", "Potencia": "1400W"}, "imgs": ["sierra,circular"]},
    {"name": "Esmeril Angular 4 1/2\"", "cat": "Herramientas Eléctricas", "price": 1290.0, "stock": 12, "brand": "Truper", "sku": "ESM-412",
     "specs": {"Disco": "4 1/2 pulgadas", "Potencia": "850W"}, "imgs": ["esmeril,grinder"], "featured": True},
    {"name": "Tubería PVC 1/2\" x 6m", "cat": "Plomería", "price": 95.0, "stock": 120, "brand": "Cresco", "sku": "PVC-12-6",
     "specs": {"Diámetro": "1/2 pulgada", "Largo": "6 metros"}, "imgs": ["pvc,plomeria"]},
    {"name": "Llave de Paso 1/2\" Bronce", "cat": "Plomería", "price": 145.0, "stock": 35, "brand": "Foset", "sku": "LLP-12B",
     "specs": {"Material": "Bronce", "Diámetro": "1/2 pulgada"}, "imgs": ["llave,paso"]},
    {"name": "Cable THW Calibre 12 (100m)", "cat": "Eléctrico", "price": 1850.0, "stock": 22, "brand": "Condumex", "sku": "CAB-12-100",
     "specs": {"Calibre": "12 AWG", "Largo": "100 metros", "Tipo": "THW"}, "imgs": ["cable,electrico"]},
    {"name": "Apagador Sencillo Blanco", "cat": "Eléctrico", "price": 32.0, "stock": 200, "brand": "Bticino", "sku": "APA-S",
     "specs": {"Tipo": "Sencillo", "Color": "Blanco"}, "imgs": ["apagador,switch"]},
    {"name": "Pintura Vinílica Blanco 19L", "cat": "Pintura", "price": 1290.0, "stock": 14, "brand": "Comex", "sku": "PIN-V19",
     "specs": {"Color": "Blanco", "Volumen": "19 litros", "Acabado": "Mate"}, "imgs": ["pintura,balde"], "featured": True},
    {"name": "Brocha 4\" Cerda Natural", "cat": "Pintura", "price": 89.0, "stock": 60, "brand": "Truper", "sku": "BRO-4",
     "specs": {"Tamaño": "4 pulgadas", "Cerda": "Natural"}, "imgs": ["brocha,pintura"]},
    {"name": "Cemento Gris 50 Kg", "cat": "Construcción", "price": 235.0, "stock": 80, "brand": "CEMEX", "sku": "CEM-50",
     "specs": {"Peso": "50 kg", "Tipo": "Portland"}, "imgs": ["cemento,construccion"]},
    {"name": "Varilla Corrugada 3/8\" x 12m", "cat": "Construcción", "price": 245.0, "stock": 90, "brand": "Deacero", "sku": "VAR-38",
     "specs": {"Diámetro": "3/8 pulgada", "Largo": "12 metros"}, "imgs": ["varilla,acero"]},
    {"name": "Casco de Seguridad Amarillo", "cat": "Seguridad Industrial", "price": 165.0, "stock": 45, "brand": "Truper", "sku": "CAS-AM",
     "specs": {"Color": "Amarillo", "Norma": "ANSI Z89.1"}, "imgs": ["casco,seguridad"]},
    {"name": "Guantes de Carnaza Reforzados", "cat": "Seguridad Industrial", "price": 78.0, "stock": 100, "brand": "Truper", "sku": "GUA-CR",
     "specs": {"Material": "Carnaza", "Talla": "Universal"}, "imgs": ["guantes,trabajo"]},
    {"name": "Tijeras de Podar Bypass", "cat": "Jardinería", "price": 198.0, "stock": 25, "brand": "Truper", "sku": "TIJ-PB",
     "specs": {"Tipo": "Bypass", "Material": "Acero al carbono"}, "imgs": ["tijeras,jardin"]},
    {"name": "Manguera Reforzada 15m", "cat": "Jardinería", "price": 320.0, "stock": 18, "brand": "Foset", "sku": "MAN-15",
     "specs": {"Largo": "15 metros", "Diámetro": "5/8 pulgada"}, "imgs": ["manguera,jardin"]},
]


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
    await db.products.create_index("category_id")
    await db.categories.create_index("slug", unique=True)
    await seed_admin()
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
