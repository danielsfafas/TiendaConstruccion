"""Sesión única de administrador."""
import os
import pytest
from starlette.testclient import TestClient

os.environ.setdefault("MONGO_URL", "mongodb://localhost:27017")
os.environ.setdefault("DB_NAME", "lozmar_test_auth_session")
os.environ.setdefault("JWT_SECRET", "test_secret_auth_sess_32_chars_minimum")
os.environ.setdefault("ADMIN_EMAIL", "admin@lozmar.com")
os.environ.setdefault("ADMIN_PASSWORD", "lozmar2026")

from server import app, hash_password, now_iso  # noqa: E402


@pytest.fixture(autouse=True)
def clean_users():
    from pymongo import MongoClient

    d = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    d.users.delete_many({})
    d.users.insert_one({
        "id": "admin-test-id",
        "email": "admin@lozmar.com",
        "password_hash": hash_password("lozmar2026"),
        "name": "Admin Test",
        "role": "admin",
        "created_at": now_iso(),
    })
    yield


def test_only_one_active_admin_session():
    with TestClient(app) as client:
        client.post("/api/auth/login", json={"email": "admin@lozmar.com", "password": "lozmar2026"})
        old_token = client.cookies.get("access_token")
        assert client.get("/api/auth/me").status_code == 200

        client.post("/api/auth/login", json={"email": "admin@lozmar.com", "password": "lozmar2026"})
        assert client.get("/api/auth/me").status_code == 200

        r_old = client.get("/api/auth/me", headers={"Authorization": f"Bearer {old_token}"})
        assert r_old.status_code == 401
        detail = r_old.json().get("detail", "")
        assert "otro" in detail.lower() or "sesión" in detail.lower()
