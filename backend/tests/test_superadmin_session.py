"""Superadmin: eliminar turnos de caja y restaurar stock."""
import os
import pytest
from pymongo import MongoClient
from starlette.testclient import TestClient

os.environ.setdefault("MONGO_URL", "mongodb://localhost:27017")
os.environ.setdefault("DB_NAME", "lozmar_test_superadmin")
os.environ.setdefault("JWT_SECRET", "test_secret_superadmin_32_chars_min")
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
    d.users.insert_many([
        {
            "id": "admin-test-id",
            "email": "admin@lozmar.com",
            "password_hash": hash_password("lozmar2026"),
            "name": "Admin Test",
            "role": "admin",
            "created_at": now_iso(),
        },
        {
            "id": "superadmin-test-id",
            "email": "superadmin@lozmar.com",
            "password_hash": hash_password("lozmar2026!"),
            "name": "Super Admin",
            "role": "superadmin",
            "created_at": now_iso(),
        },
    ])
    d.products.insert_one({
        "id": "prod-test-1",
        "name": "Martillo Test",
        "sku": "TST-1",
        "price": 100.0,
        "stock": 10,
        "description": "",
        "category_id": None,
        "images": [],
        "specifications": {},
        "brand": "Truper",
        "featured": False,
        "created_at": now_iso(),
        "updated_at": now_iso(),
    })
    yield


def _login(client: TestClient, email: str, password: str) -> None:
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200


def test_admin_cannot_delete_session(client: TestClient):
    _login(client, "admin@lozmar.com", "lozmar2026")
    sess = client.post("/api/pos/session/open", json={"opening_float": 0}).json()
    client.post(
        "/api/pos/sales",
        json={"items": [{"product_id": "prod-test-1", "qty": 2}], "amount_received": 200},
    )
    r = client.delete(f"/api/pos/session/{sess['id']}")
    assert r.status_code == 403
    assert _sync_db().products.find_one({"id": "prod-test-1"})["stock"] == 8


def test_superadmin_deletes_session_and_restores_stock(client: TestClient):
    _login(client, "superadmin@lozmar.com", "lozmar2026!")
    sess = client.post("/api/pos/session/open", json={"opening_float": 100}).json()
    client.post(
        "/api/pos/sales",
        json={"items": [{"product_id": "prod-test-1", "qty": 3}], "amount_received": 300},
    )
    session_id = sess["id"]
    r = client.delete(f"/api/pos/session/{session_id}")
    assert r.status_code == 200
    body = r.json()
    assert body["deleted"] is True
    assert body["sales_removed"] == 1
    assert body["stock_restored"]["prod-test-1"] == 3

    d = _sync_db()
    assert d.products.find_one({"id": "prod-test-1"})["stock"] == 10
    assert d.sales.count_documents({"session_id": session_id}) == 0
    assert d.cash_sessions.find_one({"id": session_id}) is None


def test_superadmin_can_use_pos(client: TestClient):
    _login(client, "superadmin@lozmar.com", "lozmar2026!")
    r = client.post("/api/pos/session/open", json={"opening_float": 0})
    assert r.status_code == 200
