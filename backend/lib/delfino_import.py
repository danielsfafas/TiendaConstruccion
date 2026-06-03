"""Importación de catálogo ERP DELFINO (productos.json) a MongoDB."""
from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, timezone
from typing import Any

KNOWN_BRANDS = [
    "truper", "dewalt", "comex", "foset", "cresco", "condumex", "bticino",
    "cemex", "deacero", "makita", "bosch", "stanley", "pretul", "voltech",
]

DEFAULT_CATEGORIES = [
    {"name": "Herramientas Manuales", "description": "Martillos, destornilladores, llaves y más para el día a día."},
    {"name": "Herramientas Eléctricas", "description": "Taladros, sierras, esmeriles y herramientas a batería."},
    {"name": "Plomería", "description": "Tuberías, conexiones, válvulas y accesorios para plomería."},
    {"name": "Eléctrico", "description": "Cables, interruptores, contactos y material eléctrico."},
    {"name": "Pintura", "description": "Pinturas, brochas, rodillos y accesorios para pintar."},
    {"name": "Construcción", "description": "Cemento, varilla, block y materiales de obra."},
    {"name": "Seguridad Industrial", "description": "Cascos, guantes, lentes y equipo de protección personal."},
    {"name": "Jardinería", "description": "Tijeras, mangueras, palas y herramientas de jardín."},
]

CATEGORY_RULES: list[tuple[str, list[str]]] = [
    ("Plomería", [
        "cpvc", "cobre", "tuber", "tubo", "conector", "válvula", "valvula",
        "llave de paso", "pvc", "plomer", "inserto", "codo", "tee", "reduccion",
        "reducción", "adaptador", "pegamento pvc", "soplete", "boquilla",
    ]),
    ("Eléctrico", [
        "cable", "contacto", "apagador", "interruptor", "thw", "eléctric",
        "electric", "mod placa", "tomacorriente", "breaker", "foco", "lámpara",
    ]),
    ("Herramientas Eléctricas", [
        "taladro", "sierra circular", "esmeril", "rotomartillo", "lijadora",
        "inalámbric", "inalambric",
    ]),
    ("Herramientas Manuales", [
        "martillo", "destornillador", "stillson", "barreta", "pinza",
        "llave allen", "dado ", "cincel",
    ]),
    ("Pintura", ["pintura", "brocha", "rodillo", "thinner", "sellador"]),
    ("Construcción", ["cemento", "varilla", "block", "malla", "yeso", "cal "]),
    ("Seguridad Industrial", ["casco", "guante", "lente", "chaleco", "arnés"]),
    ("Jardinería", ["manguera", "podar", "jardín", "jardin", "aspersor", "pala"]),
]


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def slugify(text: str) -> str:
    text = text.lower().strip()
    for a, b in [("á", "a"), ("é", "e"), ("í", "i"), ("ó", "o"), ("ú", "u"), ("ñ", "n")]:
        text = text.replace(a, b)
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")


def parse_delfino_json(raw: bytes | str) -> list[dict]:
    if isinstance(raw, bytes):
        text = raw.decode("utf-8-sig")
    else:
        text = raw
    data = json.loads(text)
    if not isinstance(data, list):
        raise ValueError("El archivo debe ser un array JSON de productos")
    return data


def infer_brand(name: str) -> str:
    lower = name.lower()
    for b in KNOWN_BRANDS:
        if b in lower:
            return b.capitalize() if b != "dewalt" else "DeWalt"
    return ""


def pick_category(name: str, cat_by_name: dict[str, str]) -> str | None:
    lower = name.lower()
    for cat_name, keywords in CATEGORY_RULES:
        if any(kw in lower for kw in keywords):
            return cat_by_name.get(cat_name)
    return cat_by_name.get("General")


def unique_sku(base: str, used: dict[str, int]) -> tuple[str, bool]:
    base = str(base).strip()
    if base not in used:
        used[base] = 1
        return base, False
    used[base] += 1
    return f"{base}-{used[base]}", True


def build_specs(row: dict) -> dict:
    specs: dict = {}
    unidad = row.get("UNIDAD")
    if unidad:
        specs["Unidad"] = str(unidad).strip()
    for i in range(2, 6):
        key = f"PRECIO {i}"
        val = row.get(key)
        if val is not None and float(val) > 0:
            specs[f"Precio mayorista {i}"] = float(val)
    return specs


def row_to_product(row: dict, sku: str, category_id: str | None) -> dict:
    name = str(row["NOMBRE"]).strip()
    brand = infer_brand(name)
    unidad = str(row.get("UNIDAD", "")).strip()
    desc = (
        f"<p>{name}</p>"
        f"<p>C\u00f3digo: <strong>{sku}</strong>"
        + (f". Marca: <strong>{brand}</strong>" if brand else "")
        + (f". Unidad: {unidad}." if unidad else ".")
        + "</p>"
    )
    return {
        "id": str(uuid.uuid4()),
        "name": name,
        "description": desc,
        "price": float(row["PRECIO 1"]),
        "stock": max(0, int(float(row.get("EXISTENCIA", 0)))),
        "category_id": category_id,
        "images": [],
        "specifications": build_specs(row),
        "sku": sku,
        "brand": brand,
        "featured": False,
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }


def rows_to_products(rows: list[dict], cat_by_name: dict[str, str]) -> tuple[list[dict], list[str]]:
    sku_used: dict[str, int] = {}
    warnings: list[str] = []
    products: list[dict] = []

    for idx, row in enumerate(rows):
        codigo = str(row.get("CODIGO", "")).strip()
        if not codigo:
            warnings.append(f"Fila {idx}: sin CODIGO, omitida")
            continue
        if "NOMBRE" not in row or "PRECIO 1" not in row:
            warnings.append(f"Fila {idx} (CODIGO {codigo}): faltan NOMBRE o PRECIO 1")
            continue
        sku, suffixed = unique_sku(codigo, sku_used)
        if suffixed:
            nombre = row.get("NOMBRE", "")
            warnings.append(f"CODIGO duplicado '{codigo}' -> SKU '{sku}' ({nombre})")
        cat_id = pick_category(str(row.get("NOMBRE", "")), cat_by_name)
        products.append(row_to_product(row, sku, cat_id))

    return products, warnings


async def seed_categories_if_empty(db) -> None:
    if await db.categories.count_documents({}) > 0:
        return
    for idx, c in enumerate(DEFAULT_CATEGORIES):
        await db.categories.insert_one({
            "id": str(uuid.uuid4()),
            "slug": slugify(c["name"]),
            "name": c["name"],
            "description": c["description"],
            "image": "",
            "parent_id": None,
            "order": idx,
            "created_at": now_iso(),
        })


async def ensure_general_category(db, cat_by_name: dict[str, str]) -> None:
    if "General" in cat_by_name:
        return
    doc = {
        "id": str(uuid.uuid4()),
        "slug": "general",
        "name": "General",
        "description": "Productos del catálogo general.",
        "image": "",
        "parent_id": None,
        "order": 99,
        "created_at": now_iso(),
    }
    await db.categories.insert_one(doc)
    cat_by_name["General"] = doc["id"]


async def load_categories(db) -> dict[str, str]:
    cats = await db.categories.find({}, {"_id": 0, "id": 1, "name": 1}).to_list(1000)
    return {c["name"]: c["id"] for c in cats}


async def import_delfino_catalog(db, rows: list[dict], mode: str = "replace") -> dict[str, Any]:
    """Importa filas DELFINO. mode: 'replace' | 'update'."""
    if mode not in ("replace", "update"):
        raise ValueError("mode debe ser 'replace' o 'update'")

    await seed_categories_if_empty(db)
    cat_by_name = await load_categories(db)
    await ensure_general_category(db, cat_by_name)

    products, warnings = rows_to_products(rows, cat_by_name)

    deleted = 0
    inserted = 0
    updated = 0

    if mode == "replace":
        res = await db.products.delete_many({})
        deleted = res.deleted_count
        if products:
            await db.products.insert_many(products)
        inserted = len(products)
    else:
        for p in products:
            existing = await db.products.find_one({"sku": p["sku"]})
            if existing:
                await db.products.update_one(
                    {"sku": p["sku"]},
                    {
                        "$set": {
                            "name": p["name"],
                            "description": p["description"],
                            "price": p["price"],
                            "stock": p["stock"],
                            "category_id": p["category_id"],
                            "specifications": p["specifications"],
                            "brand": p["brand"],
                            "updated_at": now_iso(),
                        }
                    },
                )
                updated += 1
            else:
                await db.products.insert_one(p)
                inserted += 1

    total = await db.products.count_documents({})
    skus = await db.products.distinct("sku")

    return {
        "ok": True,
        "mode": mode,
        "rows_in_file": len(rows),
        "products_prepared": len(products),
        "warnings": warnings,
        "deleted": deleted,
        "inserted": inserted,
        "updated": updated,
        "total_in_db": total,
        "unique_skus": len(skus),
        "duplicate_skus_in_db": len(skus) != total,
        "imported_at": now_iso(),
    }
