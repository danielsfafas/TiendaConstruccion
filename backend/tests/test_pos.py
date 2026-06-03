"""Tests básicos del módulo POS."""
import os
import pytest
from pymongo import MongoClient
from starlette.testclient import TestClient

os.environ.setdefault("MONGO_URL", "mongodb://localhost:27017")
os.environ.setdefault("DB_NAME", "lozmar_test_pos")
os.environ.setdefault("JWT_SECRET", "test_secret_pos_32_chars_minimum_len")
os.environ.setdefault("ADMIN_EMAIL", "admin@lozmar.com")
os.environ.setdefault("ADMIN_PASSWORD", "lozmar2026")

from server import app, hash_password, now_iso  # noqa: E402


def _sync_db():
    return MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(autouse=True)
def clean_db():
    d = _sync_db()
    d.products.delete_many({})
    d.sales.delete_many({})
    d.cash_sessions.delete_many({})
    d.users.delete_many({})
    d.users.insert_one({
        "id": "admin-test-id",
        "email": "admin@lozmar.com",
        "password_hash": hash_password("lozmar2026"),
        "name": "Admin Test",
        "role": "admin",
        "created_at": now_iso(),
    })
    d.products.insert_one({
        "id": "prod-test-1",
        "name": "Martillo Test",
        "sku": "TST-1",
        "price": 100.0,
        "stock": 5,
        "description": "",
        "category_id": None,
        "images": [],
        "specifications": {},
        "brand": "Truper",
        "featured": False,
        "created_at": "2026-01-01T00:00:00+00:00",
        "updated_at": "2026-01-01T00:00:00+00:00",
    })
    yield


def _login(c: TestClient) -> None:
    r = c.post("/api/auth/login", json={"email": "admin@lozmar.com", "password": "lozmar2026"})
    assert r.status_code == 200


def test_open_session_and_sale(client: TestClient):
    _login(client)
    r = client.post("/api/pos/session/open", json={"opening_float": 500})
    assert r.status_code == 200
    assert r.json()["status"] == "open"

    r2 = client.post(
        "/api/pos/sales",
        json={
            "items": [{"product_id": "prod-test-1", "qty": 2}],
            "amount_received": 250,
        },
    )
    assert r2.status_code == 200
    assert r2.json()["total"] == 200
    assert r2.json()["change_given"] == 50
    assert r2.json().get("ticket_number")
    assert r2.json()["items"][0].get("unit") == "Pza"

    prod = _sync_db().products.find_one({"id": "prod-test-1"})
    assert prod["stock"] == 3


def test_sale_without_session_fails(client: TestClient):
    _login(client)
    r = client.post(
        "/api/pos/sales",
        json={
            "items": [{"product_id": "prod-test-1", "qty": 1}],
            "amount_received": 100,
        },
    )
    assert r.status_code == 400


def test_insufficient_stock(client: TestClient):
    _login(client)
    client.post("/api/pos/session/open", json={"opening_float": 0})
    r = client.post(
        "/api/pos/sales",
        json={
            "items": [{"product_id": "prod-test-1", "qty": 99}],
            "amount_received": 10000,
        },
    )
    assert r.status_code == 400


def test_close_session(client: TestClient):
    _login(client)
    client.post("/api/pos/session/open", json={"opening_float": 100})
    client.post(
        "/api/pos/sales",
        json={"items": [{"product_id": "prod-test-1", "qty": 1}], "amount_received": 100},
    )
    r = client.post(
        "/api/pos/session/close",
        json={
            "closing_cash_counted": 180,
            "deductions": [{"concept": "Pago de flete", "amount": 20}],
        },
    )
    assert r.status_code == 200
    assert r.json()["status"] == "closed"
    assert r.json()["expected_cash"] == 200
    assert r.json()["expected_cash_adjusted"] == 180
    assert r.json()["cash_difference"] == 0
    assert len(r.json()["deductions"]) == 1


def test_close_session_fails_if_difference_not_zero(client: TestClient):
    _login(client)
    client.post("/api/pos/session/open", json={"opening_float": 100})
    client.post(
        "/api/pos/sales",
        json={"items": [{"product_id": "prod-test-1", "qty": 1}], "amount_received": 100},
    )
    r = client.post(
        "/api/pos/session/close",
        json={"closing_cash_counted": 150, "deductions": []},
    )
    assert r.status_code == 400
    assert "diferencia debe ser 0" in r.json()["detail"]


def test_list_and_search_sales(client: TestClient):
    _login(client)
    client.post("/api/pos/session/open", json={"opening_float": 0})
    # Crear dos ventas con folios consecutivos
    first = client.post(
        "/api/pos/sales",
        json={"items": [{"product_id": "prod-test-1", "qty": 1}], "amount_received": 100},
    ).json()
    second = client.post(
        "/api/pos/sales",
        json={"items": [{"product_id": "prod-test-1", "qty": 2}], "amount_received": 300},
    ).json()

    # Lista general
    r = client.get("/api/pos/sales")
    assert r.status_code == 200
    sales = r.json()
    assert len(sales) >= 2
    ids = {s["id"] for s in sales}
    assert first["id"] in ids and second["id"] in ids

    # Búsqueda por folio parcial
    prefix = first["ticket_number"][:4]
    r2 = client.get(f"/api/pos/sales?ticket={prefix}")
    assert r2.status_code == 200
    filtered = r2.json()
    assert any(s["id"] == first["id"] for s in filtered)

    # Detalle por ID
    r3 = client.get(f"/api/pos/sales/{second['id']}")
    assert r3.status_code == 200
    detail = r3.json()
    assert detail["id"] == second["id"]
    assert detail["ticket_number"] == second["ticket_number"]
