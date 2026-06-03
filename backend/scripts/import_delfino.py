#!/usr/bin/env python3
"""
Importa productos desde un JSON DELFINO (export ERP).

Uso:
  python scripts/import_delfino.py ruta/al/productos.json
  python scripts/import_delfino.py --update ruta/al/productos.json
"""
from __future__ import annotations

import argparse
import asyncio
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
load_dotenv(ROOT / ".env")

from lib.delfino_import import import_delfino_catalog, parse_delfino_json  # noqa: E402


async def _run(path: Path, mode: str) -> int:
    if not path.is_file():
        print(f"No se encontró {path}", file=sys.stderr)
        return 1

    raw = path.read_bytes()
    rows = parse_delfino_json(raw)

    mongo_url = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
    db_name = os.environ.get("DB_NAME", "lozmar_db")
    client = AsyncIOMotorClient(mongo_url)
    db = client[db_name]

    result = await import_delfino_catalog(db, rows, mode)
    client.close()

    print(f"Import DELFINO — {result['imported_at']}")
    print(f"Modo: {result['mode']}")
    print(f"Registros JSON: {result['rows_in_file']}")
    print(f"Productos importados: {result['products_prepared']}")
    print(f"Advertencias: {len(result['warnings'])}")
    for w in result["warnings"]:
        print(f"  {w}")
    if mode == "replace":
        print(f"Eliminados: {result['deleted']}, insertados: {result['inserted']}")
    else:
        print(f"Actualizados: {result['updated']}, nuevos: {result['inserted']}")
    print(f"Total en BD: {result['total_in_db']}, SKUs únicos: {result['unique_skus']}")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Importar catálogo DELFINO a MongoDB")
    parser.add_argument(
        "file",
        nargs="?",
        default=str(ROOT / "data" / "productos.json"),
        help="Ruta al JSON (default: backend/data/productos.json)",
    )
    parser.add_argument(
        "--update",
        action="store_true",
        help="Upsert por SKU (default: reemplazar todo el catálogo)",
    )
    args = parser.parse_args()
    mode = "update" if args.update else "replace"
    sys.exit(asyncio.run(_run(Path(args.file), mode)))


if __name__ == "__main__":
    main()
