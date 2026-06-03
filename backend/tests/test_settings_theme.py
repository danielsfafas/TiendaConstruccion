"""Permisos de tema de tienda (solo superadmin)."""
import os
import pytest
from pymongo import MongoClient
from starlette.testclient import TestClient

os.environ.setdefault("MONGO_URL", "mongodb://localhost:27017")
os.environ.setdefault("DB_NAME", "lozmar_test_settings_theme")
os.environ.setdefault("JWT_SECRET", "test_secret_theme_32_chars_minimum")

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
    d.users.delete_many({})
    d.settings.delete_many({})
    d.users.insert_many(
        [
            {
                "id": "admin-id",
                "email": "admin@lozmar.com",
                "password_hash": hash_password("lozmar2026"),
                "name": "Admin Test",
                "role": "admin",
                "created_at": now_iso(),
            },
            {
                "id": "superadmin-id",
                "email": "superadmin@lozmar.com",
                "password_hash": hash_password("lozmar2026!"),
                "name": "Super Admin",
                "role": "superadmin",
                "created_at": now_iso(),
            },
        ]
    )
    yield


def _login(c: TestClient, email: str, password: str) -> None:
    r = c.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200


def test_admin_cannot_change_theme(client: TestClient):
    _login(client, "admin@lozmar.com", "lozmar2026")
    r = client.put("/api/settings", json={"store_theme_id": "deep_blue"})
    assert r.status_code == 403


def test_superadmin_can_change_theme(client: TestClient):
    _login(client, "superadmin@lozmar.com", "lozmar2026!")
    r = client.put("/api/settings", json={"store_theme_id": "deep_blue"})
    assert r.status_code == 200
    assert r.json()["store_theme_id"] == "deep_blue"
