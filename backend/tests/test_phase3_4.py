from datetime import timedelta
import uuid
from fastapi.testclient import TestClient

from app.database import SessionLocal
from app.main import app
from app.models.auth import Role, User
from app.services.seed import seed_database
from app.utils.security import create_access_token

# Ensure seed data is present even when TestClient runs without lifespan
with SessionLocal() as _db:
    seed_database(_db)

client = TestClient(app)


def _login(email: str, password: str):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def test_login_success_and_me():
    res = _login("admin@factoryiq.local", "Admin@1234")
    assert res.status_code == 200
    data = res.json()
    assert "access_token" in data
    assert data["user"]["role_name"] == "Administrator"

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {data['access_token']}"})
    assert me.status_code == 200
    assert me.json()["email"] == "admin@factoryiq.local"


def test_invalid_credentials():
    res = _login("admin@factoryiq.local", "WrongPass999")
    assert res.status_code == 401


def test_jwt_validation_and_expired_token():
    no_auth = client.get("/api/auth/me")
    assert no_auth.status_code == 401

    bad_auth = client.get("/api/auth/me", headers={"Authorization": "Bearer invalid.jwt.token"})
    assert bad_auth.status_code == 401

    with SessionLocal() as db:
        admin = db.query(User).filter(User.email == "admin@factoryiq.local").first()
        expired = create_access_token(admin.id, expires_delta=timedelta(minutes=-5))
    exp_res = client.get("/api/auth/me", headers={"Authorization": f"Bearer {expired}"})
    assert exp_res.status_code == 401
    assert "expired" in exp_res.json()["detail"].lower()


def test_register_cannot_self_assign_admin():
    with SessionLocal() as db:
        admin_role = db.query(Role).filter(Role.name == "Administrator").first()
    res = client.post(
        "/api/auth/register",
        json={
            "full_name": "Rogue User",
            "email": f"rogue_{uuid.uuid4().hex[:6]}@example.com",
            "password": "Password123",
            "confirm_password": "Password123",
            "account_category": "internal",
            "role_id": admin_role.id,
        },
    )
    assert res.status_code == 403


def test_user_management_crud_and_inactive_restriction():
    admin_token = _login("admin@factoryiq.local", "Admin@1234").json()["access_token"]
    headers = {"Authorization": f"Bearer {admin_token}"}

    # Non-admin cannot access user management
    cust_token = _login("customer@acme.local", "Customer@1234").json()["access_token"]
    forbidden = client.get("/api/users", headers={"Authorization": f"Bearer {cust_token}"})
    assert forbidden.status_code == 403

    # Get options
    opts = client.get("/api/users/meta/options", headers=headers).json()
    eng_role = next(r for r in opts["roles"] if r["name"] == "Customer - Engineering")
    proj_id = opts["projects"][0]["id"]
    site_id = opts["sites"][0]["id"]

    # Create user with project & site access
    unique_email = f"test.user.{uuid.uuid4().hex[:6]}@acme.local"
    create_res = client.post(
        "/api/users",
        headers=headers,
        json={
            "full_name": "Test Engineer",
            "email": unique_email,
            "password": "User@1234",
            "role_id": eng_role["id"],
            "user_type": "customer",
            "department": "R&D",
            "project_ids": [proj_id],
            "site_ids": [site_id],
            "is_active": True,
        },
    )
    assert create_res.status_code == 201
    created = create_res.json()
    assert len(created["assigned_projects"]) == 1
    assert len(created["assigned_sites"]) == 1

    # Edit user & assign another role
    qual_role = next(r for r in opts["roles"] if r["name"] == "Customer - Quality / Compliance")
    edit_res = client.put(
        f"/api/users/{created['id']}",
        headers=headers,
        json={"full_name": "Updated Engineer", "role_id": qual_role["id"]},
    )
    assert edit_res.status_code == 200
    assert edit_res.json()["full_name"] == "Updated Engineer"
    assert edit_res.json()["role_name"] == "Customer - Quality / Compliance"

    # Deactivate user -> login must fail with 403
    deact = client.patch(
        f"/api/users/{created['id']}/status",
        headers=headers,
        json={"is_active": False},
    )
    assert deact.status_code == 200
    assert deact.json()["is_active"] is False

    blocked_login = _login(unique_email, "User@1234")
    assert blocked_login.status_code == 403

    # Clean up test user
    del_res = client.delete(f"/api/users/{created['id']}", headers=headers)
    assert del_res.status_code == 200


def test_dashboard_role_personas_and_project_access():
    admin_token = _login("admin@factoryiq.local", "Admin@1234").json()["access_token"]
    dash_admin = client.get("/api/dashboard/overview", headers={"Authorization": f"Bearer {admin_token}"})
    assert dash_admin.status_code == 200
    assert dash_admin.json()["persona"] == "executive"
    assert dash_admin.json()["kpis"]["total_programs"] >= 2

    cust_token = _login("customer@acme.local", "Customer@1234").json()["access_token"]
    dash_cust = client.get("/api/dashboard/overview", headers={"Authorization": f"Bearer {cust_token}"})
    assert dash_cust.status_code == 200
    assert dash_cust.json()["persona"] == "customer"
    # Customer has 2 assigned projects out of 3
    assert len(dash_cust.json()["tables"]["recent_projects"]) == 2

    qual_token = _login("quality@factoryiq.local", "Factory@1234").json()["access_token"]
    dash_qual = client.get("/api/dashboard/overview", headers={"Authorization": f"Bearer {qual_token}"})
    assert dash_qual.status_code == 200
    assert dash_qual.json()["persona"] == "quality"


def test_notifications_and_global_search():
    admin_token = _login("admin@factoryiq.local", "Admin@1234").json()["access_token"]
    headers = {"Authorization": f"Bearer {admin_token}"}

    notif_res = client.get("/api/notifications", headers=headers)
    assert notif_res.status_code == 200
    items = notif_res.json()["items"]
    assert len(items) >= 1

    mark_res = client.patch(f"/api/notifications/{items[0]['id']}/read", headers=headers)
    assert mark_res.status_code == 200
    assert mark_res.json()["is_read"] is True

    trig_res = client.post("/api/notifications/check-triggers", headers=headers)
    assert trig_res.status_code == 200

    search_res = client.get("/api/search", params={"q": "Servo"}, headers=headers)
    assert search_res.status_code == 200
    assert search_res.json()["count"] >= 1


def test_forgot_and_reset_password_workflow():
    forgot = client.post("/api/auth/forgot-password", json={"email": "exec@factoryiq.local"})
    assert forgot.status_code == 200
    token = forgot.json().get("dev_reset_token")
    assert token

    reset = client.post(
        "/api/auth/reset-password",
        json={
            "token": token,
            "new_password": "Factory@New1",
            "confirm_password": "Factory@New1",
        },
    )
    assert reset.status_code == 200

    # Login with new password, then restore original
    new_login = _login("exec@factoryiq.local", "Factory@New1")
    assert new_login.status_code == 200
    restore = client.post(
        "/api/auth/change-password",
        headers={"Authorization": f"Bearer {new_login.json()['access_token']}"},
        json={
            "current_password": "Factory@New1",
            "new_password": "Factory@1234",
            "confirm_password": "Factory@1234",
        },
    )
    assert restore.status_code == 200


def test_all_seven_seeded_accounts_login_and_idempotent_seed():
    expected_accounts = [
        ("admin@factoryiq.local", "Admin@1234", "Administrator"),
        ("exec@factoryiq.local", "Factory@1234", "Internal - Customer Success / Account Team"),
        ("prod@factoryiq.local", "Factory@1234", "Internal - Manufacturing Operations"),
        ("quality@factoryiq.local", "Factory@1234", "Internal - Quality Engineering"),
        ("supply@factoryiq.local", "Factory@1234", "Internal - Logistics / Supply Chain"),
        ("service@factoryiq.local", "Factory@1234", "Internal - Service / Repair"),
        ("customer@acme.local", "Customer@1234", "Customer - Program / Project Management"),
    ]

    # Re-run seed_database to verify idempotency
    with SessionLocal() as db:
        seed_database(db)

    for email, pwd, expected_role in expected_accounts:
        res = _login(email, pwd)
        assert res.status_code == 200, f"Login failed for {email}: {res.text}"
        body = res.json()
        assert body["access_token"]
        assert body["user"]["role_name"] == expected_role
        assert body["user"]["is_active"] is True


def test_cors_origins_parsing_and_preflight_login():
    from fastapi import FastAPI
    from fastapi.middleware.cors import CORSMiddleware
    from app.config import Settings
    from app.routers import auth as auth_router

    prod_origin = "https://nexgile-frontend1.vercel.app"

    # 1. Comma-separated with trailing slash & quotes
    s1 = Settings(APP_ENV="production", CORS_ORIGINS=f'"{prod_origin}/", https://example.com')
    assert s1.cors_origins_list == [prod_origin, "https://example.com"]

    # 2. JSON array format
    s2 = Settings(APP_ENV="production", CORS_ORIGINS=f'["{prod_origin}"]')
    assert s2.cors_origins_list == [prod_origin]

    # 3. Wildcard rejected in production & fallback to exact Vercel origin
    s3 = Settings(APP_ENV="production", CORS_ORIGINS="*")
    assert "*" not in s3.cors_origins_list
    assert prod_origin in s3.cors_origins_list

    # 4. Preflight OPTIONS /api/auth/login with production Vercel origin
    test_app = FastAPI()
    test_app.add_middleware(
        CORSMiddleware,
        allow_origins=s1.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    test_app.include_router(auth_router.router, prefix="/api")

    prod_client = TestClient(test_app)
    preflight = prod_client.options(
        "/api/auth/login",
        headers={
            "Origin": prod_origin,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert preflight.status_code == 200
    assert preflight.headers.get("access-control-allow-origin") == prod_origin
    assert "POST" in preflight.headers.get("access-control-allow-methods", "")
    assert "content-type" in preflight.headers.get("access-control-allow-headers", "").lower()

