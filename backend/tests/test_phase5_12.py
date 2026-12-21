from datetime import date
import io
import uuid
from fastapi.testclient import TestClient

from app.database import SessionLocal
from app.main import app
from app.services.seed import seed_database, seed_extended_data

with SessionLocal() as _db:
    seed_database(_db)
    seed_extended_data(_db)

client = TestClient(app)


def _headers(email: str, password: str):
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_projects_crud_milestones_work_orders_and_permissions():
    admin_h = _headers("admin@factoryiq.local", "Admin@1234")
    cust_h = _headers("customer@acme.local", "Customer@1234")

    # Portfolio & options
    pf = client.get("/api/projects/portfolio", headers=admin_h)
    assert pf.status_code == 200
    assert pf.json()["total_programs"] >= 2

    opts = client.get("/api/projects/meta/options", headers=admin_h).json()
    prog_id = opts["programs"][0]["id"]
    site_id = opts["sites"][0]["id"]

    # Customer cannot create project (projects:write not granted)
    deny = client.post(
        "/api/projects",
        headers=cust_h,
        json={"code": "PRJ-DENY", "name": "Denied", "program_id": prog_id, "site_id": site_id},
    )
    assert deny.status_code == 403

    # Admin creates project, milestone, and work order
    code = f"PRJ-{uuid.uuid4().hex[:6].upper()}"
    cr = client.post(
        "/api/projects",
        headers=admin_h,
        json={"code": code, "name": "Automated Test Project", "program_id": prog_id, "site_id": site_id, "npi_stage": "evt"},
    )
    assert cr.status_code == 201
    proj_id = cr.json()["id"]

    ms = client.post(
        f"/api/projects/{proj_id}/milestones",
        headers=admin_h,
        json={"title": "EVT Gate Review", "stage_gate": "EVT", "due_date": date.today().isoformat()},
    )
    assert ms.status_code == 201
    ms_id = ms.json()["id"]

    ap = client.patch(
        f"/api/projects/milestones/{ms_id}",
        headers=admin_h,
        json={"status": "completed", "approval_status": "approved", "progress_pct": 100.0},
    )
    assert ap.status_code == 200
    assert ap.json()["approval_status"] == "approved"

    wo_num = f"WO-{uuid.uuid4().hex[:6].upper()}"
    wo = client.post(
        "/api/projects/work-orders",
        headers=admin_h,
        json={"wo_number": wo_num, "project_id": proj_id, "site_id": site_id, "part_number": "ASM-TEST-1", "quantity_planned": 50},
    )
    assert wo.status_code == 201


def test_production_records_capacity_inspections_and_csv():
    prod_h = _headers("prod@factoryiq.local", "Factory@1234")

    dash = client.get("/api/production/dashboard", headers=prod_h)
    assert dash.status_code == 200
    assert "kpis" in dash.json()

    cap = client.get("/api/production/capacity", headers=prod_h)
    assert cap.status_code == 200
    assert len(cap.json()) >= 1

    lines = client.get("/api/production/lines", headers=prod_h).json()
    wos = client.get("/api/projects/work-orders/list", headers=prod_h).json()

    rec = client.post(
        "/api/production/records",
        headers=prod_h,
        json={
            "work_order_id": wos[0]["id"],
            "production_line_id": lines[0]["id"],
            "record_date": date.today().isoformat(),
            "shift": "B",
            "planned_qty": 100,
            "actual_qty": 100,
            "wip_qty": 5,
            "good_qty": 95,
            "rework_qty": 5,
            "scrap_qty": 0,
        },
    )
    assert rec.status_code == 201
    assert rec.json()["yield_pct"] == 95.0

    insp = client.get("/api/production/inspections", headers=prod_h)
    assert insp.status_code == 200
    assert len(insp.json()["pareto"]) >= 1

    csv_res = client.get("/api/production/export?format=csv", headers=prod_h)
    assert csv_res.status_code == 200
    assert "WorkOrderID" in csv_res.text


def test_quality_ncr_capa_spc_and_certifications():
    qual_h = _headers("quality@factoryiq.local", "Factory@1234")

    qdash = client.get("/api/quality/dashboard", headers=qual_h)
    assert qdash.status_code == 200

    projects = client.get("/api/projects", headers=qual_h).json()
    ncr_num = f"NCR-{uuid.uuid4().hex[:6].upper()}"
    ncr = client.post(
        "/api/quality/ncrs",
        headers=qual_h,
        json={"ncr_number": ncr_num, "project_id": projects[0]["id"], "defect_type": "Solder Void"},
    )
    assert ncr.status_code == 201
    ncr_id = ncr.json()["id"]

    upd = client.patch(f"/api/quality/ncrs/{ncr_id}", headers=qual_h, json={"status": "containment"})
    assert upd.status_code == 200
    assert upd.json()["status"] == "containment"

    capa_num = f"CAPA-{uuid.uuid4().hex[:6].upper()}"
    capa = client.post(
        "/api/quality/capas",
        headers=qual_h,
        json={"capa_number": capa_num, "project_id": projects[0]["id"], "ncr_id": ncr_id, "title": "Reflow Tune", "methodology": "5_why"},
    )
    assert capa.status_code == 201

    spc = client.get("/api/quality/spc", headers=qual_h)
    assert spc.status_code == 200
    assert spc.json()["stats"]["cp"] is not None
    assert spc.json()["stats"]["cpk"] is not None

    bad_spc = client.post(
        "/api/quality/spc",
        headers=qual_h,
        json={"project_id": projects[0]["id"], "parameter_name": "Bad", "measured_value": 5.0, "usl": 4.0, "lsl": 5.0},
    )
    assert bad_spc.status_code == 400


def test_supply_chain_pos_inventory_shipments_and_forecasts():
    sup_h = _headers("supply@factoryiq.local", "Factory@1234")

    sups = client.get("/api/supply-chain/suppliers", headers=sup_h).json()
    assert len(sups) >= 1

    po_num = f"PO-{uuid.uuid4().hex[:6].upper()}"
    po = client.post(
        "/api/supply-chain/purchase-orders",
        headers=sup_h,
        json={"po_number": po_num, "supplier_id": sups[0]["id"], "order_date": date.today().isoformat(), "total_amount": 5000.0, "ordered_qty": 50},
    )
    assert po.status_code == 201

    inv = client.get("/api/supply-chain/inventory", headers=sup_h).json()
    assert len(inv) >= 1
    adj = client.post(
        f"/api/supply-chain/inventory/{inv[0]['id']}/adjust",
        headers=sup_h,
        json={"movement_type": "receipt", "quantity": 10, "reference": po_num},
    )
    assert adj.status_code == 200
    assert adj.json()["quantity_on_hand"] == inv[0]["quantity_on_hand"] + 10


def test_after_sales_rma_repairs_warranty_and_spares():
    svc_h = _headers("service@factoryiq.local", "Factory@1234")

    dash = client.get("/api/after-sales/dashboard", headers=svc_h)
    assert dash.status_code == 200

    rma_num = f"RMA-{uuid.uuid4().hex[:6].upper()}"
    rma = client.post(
        "/api/after-sales/rmas",
        headers=svc_h,
        json={"rma_number": rma_num, "customer_account_id": 1, "part_number": "ASM-SRV-400", "failure_reason": "Power rail short", "quantity": 1},
    )
    assert rma.status_code == 201

    rep = client.post(
        "/api/after-sales/repairs",
        headers=svc_h,
        json={"case_number": f"REP-{uuid.uuid4().hex[:6].upper()}", "rma_id": rma.json()["id"], "diagnosis": "Blown MOSFET", "quotation_amount": 120.0},
    )
    assert rep.status_code == 201

    assert len(client.get("/api/after-sales/spare-parts", headers=svc_h).json()) >= 1
    assert len(client.get("/api/after-sales/eol-notices", headers=svc_h).json()) >= 1


def test_documents_upload_download_approval_bulk_zip_and_comments():
    admin_h = _headers("admin@factoryiq.local", "Admin@1234")
    doc_num = f"DOC-{uuid.uuid4().hex[:6].upper()}"

    up = client.post(
        "/api/documents/upload",
        headers=admin_h,
        data={"doc_number": doc_num, "title": "Test Spec PDF", "category": "engineering", "change_notes": "v1"},
        files={"file": ("test_spec.txt", io.BytesIO(b"FactoryIQ specification content"), "text/plain")},
    )
    assert up.status_code == 201
    doc_id = up.json()["id"]

    # Blocked file extension
    bad_up = client.post(
        "/api/documents/upload",
        headers=admin_h,
        data={"doc_number": f"{doc_num}-BAD", "title": "Bad", "category": "engineering"},
        files={"file": ("malware.exe", io.BytesIO(b"MZ"), "application/octet-stream")},
    )
    assert bad_up.status_code == 400

    dl = client.get(f"/api/documents/{doc_id}/download", headers=admin_h)
    assert dl.status_code == 200
    assert b"FactoryIQ specification content" in dl.content

    app_res = client.patch(f"/api/documents/{doc_id}/approval", headers=admin_h, json={"approval_status": "approved"})
    assert app_res.status_code == 200
    assert app_res.json()["approval_status"] == "approved"

    zip_res = client.post("/api/documents/bulk-package", headers=admin_h, json={"document_ids": [doc_id]})
    assert zip_res.status_code == 200
    assert zip_res.headers["content-type"] == "application/zip"

    c_res = client.post("/api/documents/comments", headers=admin_h, json={"entity_type": "project", "entity_id": 1, "body": "Approved for DVT"})
    assert c_res.status_code == 201


def test_analytics_exports_and_integrations():
    admin_h = _headers("admin@factoryiq.local", "Admin@1234")
    prod_h = _headers("prod@factoryiq.local", "Factory@1234")

    # Production role does not have analytics:read
    assert client.get("/api/analytics/executive", headers=prod_h).status_code == 403

    ex = client.get("/api/analytics/executive", headers=admin_h)
    assert ex.status_code == 200
    assert "risk_indicators" in ex.json()

    pdf = client.get("/api/analytics/export?report_type=executive&format=pdf", headers=admin_h)
    assert pdf.status_code == 200
    assert pdf.content.startswith(b"%PDF-1.4")

    csv_r = client.get("/api/analytics/export?report_type=executive&format=csv", headers=admin_h)
    assert csv_r.status_code == 200
    assert "Code,Name,Stage" in csv_r.text

    integ = client.get("/api/integrations/status", headers=admin_h)
    assert integ.status_code == 200
    assert all(s["connected"] is False for s in integ.json()["systems"])

    sync = client.post("/api/integrations/sync/ERP", headers=admin_h)
    assert sync.status_code == 200
    assert sync.json()["status"] == "simulated_ok"
