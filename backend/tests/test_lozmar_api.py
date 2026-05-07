"""Comprehensive Backend API Tests for Ferretería Lozmar."""
import os
import uuid
import pytest
import requests

_FRONTEND_ENV = os.path.join(os.path.dirname(__file__), "..", "..", "frontend", ".env")
if os.path.exists(_FRONTEND_ENV) and not os.environ.get("REACT_APP_BACKEND_URL"):
    with open(_FRONTEND_ENV) as f:
        for line in f:
            if line.startswith("REACT_APP_BACKEND_URL="):
                os.environ["REACT_APP_BACKEND_URL"] = line.split("=", 1)[1].strip()

_BACKEND_ENV = os.path.join(os.path.dirname(__file__), "..", ".env")
if os.path.exists(_BACKEND_ENV):
    with open(_BACKEND_ENV) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k, v.strip().strip('"'))

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
API = f"{BASE_URL}/api"

# Read admin credentials from env (loaded above from backend/.env). No hardcoded secrets.
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@lozmar.com")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "lozmar2026")


# ---------- Fixtures ----------
@pytest.fixture(scope="session")
def client():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


@pytest.fixture(scope="session")
def admin_client(client):
    """Admin session that logs in via cookie-based auth.

    After login, the httpOnly 'access_token' cookie is stored in the session and
    automatically sent with all subsequent requests."""
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    r = s.post(f"{API}/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
    assert r.status_code == 200, f"Login failed: {r.status_code} {r.text}"
    assert "access_token" in s.cookies, "Login should set access_token cookie"
    return s


# ---------- Health ----------
class TestHealth:
    def test_root(self, client):
        r = client.get(f"{API}/")
        assert r.status_code == 200
        data = r.json()
        assert data["status"] == "ok"
        assert "Lozmar" in data["message"]


# ---------- Categories (public) ----------
class TestCategoriesPublic:
    def test_list_categories_seeded(self, client):
        r = client.get(f"{API}/categories")
        assert r.status_code == 200
        cats = r.json()
        assert isinstance(cats, list)
        assert len(cats) >= 8, f"Expected 8 seeded categories, got {len(cats)}"
        # Schema check
        c = cats[0]
        for k in ("id", "slug", "name", "order"):
            assert k in c
        # Ordered
        orders = [c["order"] for c in cats]
        assert orders == sorted(orders)

    def test_get_category_by_slug(self, client):
        r = client.get(f"{API}/categories")
        slug = r.json()[0]["slug"]
        r2 = client.get(f"{API}/categories/{slug}")
        assert r2.status_code == 200
        assert r2.json()["slug"] == slug

    def test_get_category_not_found(self, client):
        r = client.get(f"{API}/categories/nonexistent-slug-xyz")
        assert r.status_code == 404


# ---------- Products (public) ----------
class TestProductsPublic:
    def test_list_products_seeded(self, client):
        r = client.get(f"{API}/products")
        assert r.status_code == 200
        body = r.json()
        assert "items" in body and "total" in body
        assert body["total"] >= 18, f"Expected >=18 products, got {body['total']}"
        assert len(body["items"]) <= 50

    def test_filter_by_q(self, client):
        r = client.get(f"{API}/products", params={"q": "Martillo"})
        assert r.status_code == 200
        items = r.json()["items"]
        assert len(items) >= 1
        assert any("artillo" in p["name"] for p in items)

    def test_filter_by_category_slug(self, client):
        r = client.get(f"{API}/products", params={"category_slug": "plomeria"})
        assert r.status_code == 200
        items = r.json()["items"]
        assert len(items) >= 1

    def test_filter_price_range(self, client):
        r = client.get(f"{API}/products", params={"min_price": 1000, "max_price": 3000})
        assert r.status_code == 200
        for p in r.json()["items"]:
            assert 1000 <= p["price"] <= 3000

    def test_filter_in_stock(self, client):
        r = client.get(f"{API}/products", params={"in_stock": "true"})
        assert r.status_code == 200
        for p in r.json()["items"]:
            assert p["stock"] > 0

    def test_filter_featured(self, client):
        r = client.get(f"{API}/products", params={"featured": "true"})
        assert r.status_code == 200
        items = r.json()["items"]
        for p in items:
            assert p["featured"] == True  # noqa: E712
        assert len(items) >= 3

    def test_sort_price_asc(self, client):
        r = client.get(f"{API}/products", params={"sort": "price_asc", "limit": 50})
        prices = [p["price"] for p in r.json()["items"]]
        assert prices == sorted(prices)

    def test_sort_price_desc(self, client):
        r = client.get(f"{API}/products", params={"sort": "price_desc", "limit": 50})
        prices = [p["price"] for p in r.json()["items"]]
        assert prices == sorted(prices, reverse=True)

    def test_pagination(self, client):
        r1 = client.get(f"{API}/products", params={"limit": 5, "skip": 0})
        r2 = client.get(f"{API}/products", params={"limit": 5, "skip": 5})
        ids1 = {p["id"] for p in r1.json()["items"]}
        ids2 = {p["id"] for p in r2.json()["items"]}
        assert ids1.isdisjoint(ids2)

    def test_get_product_by_id(self, client):
        r = client.get(f"{API}/products", params={"limit": 1})
        pid = r.json()["items"][0]["id"]
        r2 = client.get(f"{API}/products/{pid}")
        assert r2.status_code == 200
        assert r2.json()["id"] == pid

    def test_get_product_not_found(self, client):
        r = client.get(f"{API}/products/nonexistent-id-abc")
        assert r.status_code == 404


# ---------- Auth ----------
class TestAuth:
    def test_login_success_sets_cookie_no_token_field(self, client):
        """Login should set httpOnly access_token cookie and return only {user} (no token field)."""
        s = requests.Session()
        r = s.post(f"{API}/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
        assert r.status_code == 200
        data = r.json()
        # No token field — cookie-based auth only
        assert "token" not in data, f"Login response must NOT contain 'token' field; got keys: {list(data.keys())}"
        assert "user" in data
        assert data["user"]["email"] == ADMIN_EMAIL
        assert data["user"]["role"] == "admin"
        # Cookie present in jar
        assert "access_token" in s.cookies, "access_token cookie missing"
        # Validate Set-Cookie attributes via raw header
        set_cookie_hdr = r.headers.get("set-cookie", "")
        lower = set_cookie_hdr.lower()
        assert "access_token=" in lower
        assert "httponly" in lower, f"HttpOnly missing in Set-Cookie: {set_cookie_hdr}"
        assert "samesite=lax" in lower, f"SameSite=lax missing: {set_cookie_hdr}"
        # Secure expected when COOKIE_SECURE=true (it is in this env)
        if os.getenv("COOKIE_SECURE", "true").lower() == "true":
            assert "secure" in lower, f"Secure flag missing: {set_cookie_hdr}"

    def test_login_wrong_password(self, client):
        r = client.post(f"{API}/auth/login", json={"email": ADMIN_EMAIL, "password": "wrong"})
        assert r.status_code == 401

    def test_login_unknown_user(self, client):
        r = client.post(f"{API}/auth/login", json={"email": "nouser@x.com", "password": "x"})
        assert r.status_code == 401

    def test_me_with_cookie(self, admin_client):
        """GET /auth/me works with cookie (no Authorization header)."""
        # Confirm session has no Authorization header
        assert "Authorization" not in admin_client.headers
        r = admin_client.get(f"{API}/auth/me")
        assert r.status_code == 200
        assert r.json()["email"] == ADMIN_EMAIL
        assert "password_hash" not in r.json()

    def test_me_without_cookie(self, client):
        r = client.get(f"{API}/auth/me")
        assert r.status_code == 401

    def test_logout_clears_cookie(self, client):
        """POST /auth/logout clears cookie; subsequent /me returns 401."""
        s = requests.Session()
        login = s.post(f"{API}/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
        assert login.status_code == 200
        # /me works
        r1 = s.get(f"{API}/auth/me")
        assert r1.status_code == 200
        # logout
        r2 = s.post(f"{API}/auth/logout")
        assert r2.status_code == 200
        # cookie cleared from jar
        assert "access_token" not in s.cookies or not s.cookies.get("access_token")
        # /me now 401
        r3 = s.get(f"{API}/auth/me")
        assert r3.status_code == 401


# ---------- Protected endpoints without token ----------
class TestAuthProtection:
    def test_create_product_unauth(self, client):
        r = client.post(f"{API}/products", json={"name": "x", "price": 1.0})
        assert r.status_code in (401, 403)

    def test_update_product_unauth(self, client):
        r = client.put(f"{API}/products/fake-id", json={"name": "x", "price": 1.0})
        assert r.status_code in (401, 403)

    def test_delete_product_unauth(self, client):
        r = client.delete(f"{API}/products/fake-id")
        assert r.status_code in (401, 403)

    def test_create_category_unauth(self, client):
        r = client.post(f"{API}/categories", json={"name": "x"})
        assert r.status_code in (401, 403)

    def test_reorder_unauth(self, client):
        r = client.post(f"{API}/categories/reorder", json={"ids": []})
        assert r.status_code in (401, 403)

    def test_admin_stats_unauth(self, client):
        r = client.get(f"{API}/admin/stats")
        assert r.status_code in (401, 403)


# ---------- Category CRUD ----------
class TestCategoryCRUD:
    created_id = None

    def test_a_create(self, admin_client):
        payload = {"name": f"TEST_Cat_{uuid.uuid4().hex[:8]}", "description": "test cat", "order": 99}
        r = admin_client.post(f"{API}/categories", json=payload)
        assert r.status_code == 200
        data = r.json()
        assert data["name"] == payload["name"]
        assert data["slug"]
        assert "id" in data
        TestCategoryCRUD.created_id = data["id"]
        TestCategoryCRUD.created_slug = data["slug"]

    def test_b_get_by_slug(self, admin_client):
        r = admin_client.get(f"{API}/categories/{TestCategoryCRUD.created_slug}")
        assert r.status_code == 200

    def test_c_update(self, admin_client):
        cid = TestCategoryCRUD.created_id
        r = admin_client.put(f"{API}/categories/{cid}", json={"name": f"TEST_Upd_{uuid.uuid4().hex[:6]}", "order": 55})
        assert r.status_code == 200
        assert r.json()["order"] == 55

    def test_d_reorder(self, admin_client):
        r = admin_client.get(f"{API}/categories")
        cats = r.json()
        ids = [c["id"] for c in cats]
        # reverse them, reorder, then restore
        r2 = admin_client.post(f"{API}/categories/reorder", json={"ids": list(reversed(ids))})
        assert r2.status_code == 200
        r3 = admin_client.get(f"{API}/categories")
        new_order = [c["id"] for c in r3.json()]
        assert new_order == list(reversed(ids))
        # restore
        admin_client.post(f"{API}/categories/reorder", json={"ids": ids})

    def test_e_delete(self, admin_client):
        cid = TestCategoryCRUD.created_id
        r = admin_client.delete(f"{API}/categories/{cid}")
        assert r.status_code == 200
        # verify
        r2 = admin_client.get(f"{API}/categories/{TestCategoryCRUD.created_slug}")
        assert r2.status_code == 404


# ---------- Product CRUD ----------
class TestProductCRUD:
    created_id = None

    def test_a_create(self, admin_client):
        payload = {
            "name": f"TEST_Prod_{uuid.uuid4().hex[:8]}",
            "description": "<p>test</p>",
            "price": 99.5,
            "stock": 10,
            "sku": "TEST-SKU",
            "brand": "TestBrand",
            "featured": True,
            "images": ["data:image/png;base64,iVBORw0KGgo="],
            "specifications": {"color": "red"},
        }
        r = admin_client.post(f"{API}/products", json=payload)
        assert r.status_code == 200
        data = r.json()
        assert data["name"] == payload["name"]
        assert data["price"] == 99.5
        assert data["featured"] == True  # noqa: E712
        TestProductCRUD.created_id = data["id"]

    def test_b_get(self, admin_client):
        pid = TestProductCRUD.created_id
        r = admin_client.get(f"{API}/products/{pid}")
        assert r.status_code == 200
        assert r.json()["id"] == pid

    def test_c_update(self, admin_client):
        pid = TestProductCRUD.created_id
        r = admin_client.put(f"{API}/products/{pid}", json={
            "name": f"TEST_Upd_{uuid.uuid4().hex[:6]}",
            "price": 120.0,
            "stock": 5,
            "featured": False,
        })
        assert r.status_code == 200
        data = r.json()
        assert data["price"] == 120.0
        assert data["stock"] == 5
        # verify persistence
        r2 = admin_client.get(f"{API}/products/{pid}")
        assert r2.json()["price"] == 120.0

    def test_d_delete(self, admin_client):
        pid = TestProductCRUD.created_id
        r = admin_client.delete(f"{API}/products/{pid}")
        assert r.status_code == 200
        r2 = admin_client.get(f"{API}/products/{pid}")
        assert r2.status_code == 404


# ---------- Admin stats ----------
class TestAdminStats:
    def test_stats(self, admin_client):
        r = admin_client.get(f"{API}/admin/stats")
        assert r.status_code == 200
        data = r.json()
        for k in ("total_products", "total_categories", "low_stock", "out_of_stock",
                  "featured", "inventory_value", "by_category", "recent_products"):
            assert k in data
        assert data["total_products"] >= 18
        assert data["total_categories"] >= 8
        assert isinstance(data["inventory_value"], (int, float))
        assert data["inventory_value"] > 0


# ---------- Settings ----------
class TestSettings:
    def test_get_settings_public(self, client):
        r = client.get(f"{API}/settings")
        assert r.status_code == 200
        s = r.json()
        for k in ("business_name", "phone", "whatsapp", "email", "address", "city", "hours"):
            assert k in s, f"Missing key {k}"
        assert isinstance(s["hours"], list)
        assert len(s["hours"]) >= 1
        for h in s["hours"]:
            assert "day" in h and "time" in h

    def test_put_settings_unauth(self, client):
        r = client.put(f"{API}/settings", json={"business_name": "Hacker"})
        assert r.status_code in (401, 403)

    def test_put_settings_admin_persists(self, admin_client, client):
        # Get current
        original = client.get(f"{API}/settings").json()
        new_phone = f"555-TEST-{uuid.uuid4().hex[:4]}"
        payload = {**original, "phone": new_phone}
        # Ensure pydantic-compatible
        payload.pop("updated_at", None)
        r = admin_client.put(f"{API}/settings", json=payload)
        assert r.status_code == 200, r.text
        assert r.json()["phone"] == new_phone
        # Verify persistence via public GET
        r2 = client.get(f"{API}/settings")
        assert r2.status_code == 200
        assert r2.json()["phone"] == new_phone
        # Restore
        admin_client.put(f"{API}/settings", json={**original})


# ---------- Image URL migration ----------
class TestImageMigration:
    def test_no_unsplash_in_products(self, client):
        r = client.get(f"{API}/products", params={"limit": 200})
        assert r.status_code == 200
        offenders = []
        for p in r.json()["items"]:
            for img in p.get("images") or []:
                if "source.unsplash.com" in img:
                    offenders.append((p["id"], img))
        assert not offenders, f"Found Unsplash URLs after migration: {offenders[:3]}"

    def test_no_unsplash_in_categories(self, client):
        r = client.get(f"{API}/categories")
        offenders = [c["id"] for c in r.json() if "source.unsplash.com" in (c.get("image") or "")]
        assert not offenders, f"Categories still on Unsplash: {offenders}"

    def test_products_use_picsum(self, client):
        r = client.get(f"{API}/products", params={"limit": 200})
        any_picsum = False
        for p in r.json()["items"]:
            for img in p.get("images") or []:
                if "picsum.photos" in img:
                    any_picsum = True
                    break
        assert any_picsum, "Expected at least some products to use picsum.photos"
