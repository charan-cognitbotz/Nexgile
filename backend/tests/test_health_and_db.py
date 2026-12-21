from fastapi.testclient import TestClient
from sqlalchemy import text

from app.database import engine
from app.main import app


client = TestClient(app)


def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "running"
    assert "FactoryIQ" in data["name"]


def test_health_and_sqlite_connectivity():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["database"] == "connected"
    assert data["engine"] == "sqlite"


def test_sqlite_tables_and_foreign_keys():
    with engine.connect() as conn:
        fk_status = conn.execute(text("PRAGMA foreign_keys;")).scalar()
        assert fk_status == 1

        rows = conn.execute(
            text("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;")
        ).fetchall()
        table_names = {row[0] for row in rows}

    expected_tables = {
        "users",
        "roles",
        "permissions",
        "role_permissions",
        "user_project_access",
        "customer_accounts",
        "sites",
        "programs",
        "projects",
        "milestones",
        "work_orders",
        "production_lines",
        "production_records",
        "quality_issues",
        "ncrs",
        "capas",
        "audits",
        "certifications",
        "suppliers",
        "purchase_orders",
        "inventory",
        "shipments",
        "forecasts",
        "boms",
        "ecos",
        "rmas",
        "repair_cases",
        "warranty_claims",
        "spare_parts",
        "eol_notices",
        "documents",
        "document_versions",
        "comments",
        "notifications",
        "activity_logs",
        "reports",
    }
    missing = expected_tables - table_names
    assert not missing, f"Missing tables in SQLite database: {missing}"
