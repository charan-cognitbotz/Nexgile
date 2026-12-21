from typing import Any, Dict, List
from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies.auth import get_current_user, get_user_permission_codes
from app.models.after_sales import RMA, RepairCase, SparePart, WarrantyClaim
from app.models.auth import User
from app.models.collaboration import Document, Notification
from app.models.production import ProductionLine, ProductionRecord
from app.models.program import Milestone, Program, Project, WorkOrder
from app.models.quality import Audit, CAPA, Certification, NCR, QualityIssue
from app.models.supply_chain import Inventory, PurchaseOrder, Shipment, Supplier

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


def _determine_dashboard_persona(user: User) -> str:
    role_name = (user.role.name if user.role else "").lower()
    if user.user_type == "customer":
        return "customer"
    if "quality" in role_name:
        return "quality"
    if "production" in role_name or "manufacturing" in role_name:
        return "production"
    if "supply" in role_name or "logistics" in role_name:
        return "supply_chain"
    if "service" in role_name or "repair" in role_name:
        return "service"
    return "executive"


@router.get("/overview")
def get_dashboard_overview(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    perms = get_user_permission_codes(current_user)
    is_admin = current_user.role and current_user.role.name == "Administrator"

    def can(perm: str) -> bool:
        return is_admin or perm in perms

    # Project-level filtering for users with explicit project assignments
    assigned_project_ids = [pa.project_id for pa in (current_user.project_access or [])]

    proj_query = db.query(Project)
    if assigned_project_ids and not is_admin:
        proj_query = proj_query.filter(Project.id.in_(assigned_project_ids))

    projects = proj_query.order_by(Project.created_at.desc()).all()
    programs_count = db.query(func.count(Program.id)).scalar() or 0
    active_projects_count = sum(1 for p in projects if p.status in ("active", "at_risk"))

    wo_query = db.query(WorkOrder)
    if assigned_project_ids and not is_admin:
        wo_query = wo_query.filter(WorkOrder.project_id.in_(assigned_project_ids))
    work_orders = wo_query.all()

    prod_records = db.query(ProductionRecord).order_by(ProductionRecord.record_date.asc()).all()
    avg_yield = round(
        sum(r.yield_pct for r in prod_records) / len(prod_records), 1
    ) if prod_records else 0.0
    has_sample_prod = any(r.is_sample_data for r in prod_records)

    open_qi_count = db.query(func.count(QualityIssue.id)).filter(QualityIssue.status != "closed").scalar() or 0
    pending_po_count = db.query(func.count(PurchaseOrder.id)).filter(
        PurchaseOrder.status.in_(["issued", "pending_delivery"])
    ).scalar() or 0
    active_shipments_count = db.query(func.count(Shipment.id)).filter(
        Shipment.status != "delivered"
    ).scalar() or 0
    open_rma_count = db.query(func.count(RMA.id)).filter(RMA.status != "closed").scalar() or 0

    kpis = {
        "total_programs": programs_count if can("projects:read") else None,
        "active_projects": active_projects_count if can("projects:read") else None,
        "production_orders": len(work_orders) if can("production:read") or can("projects:read") else None,
        "production_yield": avg_yield if can("production:read") else None,
        "open_quality_issues": open_qi_count if can("quality:read") else None,
        "pending_purchase_orders": pending_po_count if can("supply_chain:read") else None,
        "active_shipments": active_shipments_count if can("supply_chain:read") else None,
        "open_service_requests": open_rma_count if can("after_sales:read") else None,
        "includes_sample_data": has_sample_prod,
    }

    # Charts
    production_trends = [
        {
            "date": r.record_date.isoformat(),
            "actual": r.actual_qty,
            "planned": r.planned_qty,
            "yield_pct": r.yield_pct,
            "oee_pct": r.oee_pct,
            "is_sample": r.is_sample_data,
        }
        for r in prod_records
    ] if can("production:read") else []

    # Quality defect trends (derived from NCRs & Quality Issues + sample baseline)
    quality_issues = db.query(QualityIssue).order_by(QualityIssue.detected_at.desc()).all() if can("quality:read") else []
    quality_defect_trends = [
        {"period": "W1", "defects": 5, "resolved": 4, "is_sample": True},
        {"period": "W2", "defects": 7, "resolved": 6, "is_sample": True},
        {"period": "W3", "defects": 4, "resolved": 4, "is_sample": True},
        {"period": "W4", "defects": max(len(quality_issues), 2), "resolved": sum(1 for q in quality_issues if q.status == "closed"), "is_sample": False},
    ] if can("quality:read") else []

    status_counts: Dict[str, int] = {}
    for p in projects:
        status_counts[p.status] = status_counts.get(p.status, 0) + 1
    project_status_distribution = [
        {"name": k.replace("_", " ").title(), "value": v} for k, v in status_counts.items()
    ] if can("projects:read") else []

    shipments = db.query(Shipment).order_by(Shipment.created_at.desc()).all() if can("supply_chain:read") else []
    suppliers = db.query(Supplier).all() if can("supply_chain:read") else []
    delivery_performance = [
        {
            "supplier": s.name[:18],
            "on_time_pct": s.on_time_delivery_pct,
            "quality_pct": s.quality_rating_pct,
        }
        for s in suppliers
    ] if can("supply_chain:read") else []

    po_status_counts: Dict[str, int] = {}
    if can("supply_chain:read"):
        for po in db.query(PurchaseOrder).all():
            po_status_counts[po.status] = po_status_counts.get(po.status, 0) + 1
    supply_chain_status = [
        {"status": k.replace("_", " ").title(), "count": v} for k, v in po_status_counts.items()
    ]

    # Tables
    recent_projects = [
        {
            "id": p.id,
            "code": p.code,
            "name": p.name,
            "npi_stage": p.npi_stage.upper(),
            "health_status": p.health_status,
            "progress_pct": p.progress_pct,
            "status": p.status,
            "target_date": p.target_date.isoformat() if p.target_date else None,
        }
        for p in projects[:10]
    ] if can("projects:read") else []

    recent_production = [
        {
            "id": r.id,
            "date": r.record_date.isoformat(),
            "shift": r.shift,
            "planned_qty": r.planned_qty,
            "actual_qty": r.actual_qty,
            "wip_qty": r.wip_qty,
            "yield_pct": r.yield_pct,
            "status": "sample" if r.is_sample_data else "recorded",
        }
        for r in reversed(prod_records[-10:])
    ] if can("production:read") else []

    open_quality_list = [
        {
            "id": q.id,
            "code": q.issue_code,
            "title": q.title,
            "severity": q.severity,
            "status": q.status,
            "detected_at": q.detected_at.isoformat(),
        }
        for q in quality_issues if q.status != "closed"
    ][:10]

    pending_approvals = [
        {
            "id": d.id,
            "doc_number": d.doc_number,
            "title": d.title,
            "category": d.category,
            "approval_status": d.approval_status,
            "version": d.current_version,
        }
        for d in db.query(Document).filter(Document.approval_status == "in_review").all()
    ] if can("documents:read") else []

    recent_shipments = [
        {
            "id": s.id,
            "tracking_number": s.tracking_number,
            "carrier": s.carrier,
            "origin": s.origin,
            "destination": s.destination,
            "eta_date": s.eta_date.isoformat() if s.eta_date else None,
            "status": s.status,
        }
        for s in shipments[:10]
    ]

    latest_notifications = [
        {
            "id": n.id,
            "title": n.title,
            "message": n.message,
            "category": n.category,
            "severity": n.severity,
            "is_read": n.is_read,
            "created_at": n.created_at.isoformat(),
        }
        for n in db.query(Notification)
        .filter(Notification.user_id == current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(8)
        .all()
    ]

    # Quick Actions filtered by permissions
    all_actions = [
        {"key": "create_project", "label": "Create Project", "permission": "projects:write", "route": "/projects"},
        {"key": "create_work_order", "label": "Create Work Order", "permission": "production:write", "route": "/production"},
        {"key": "report_quality", "label": "Report Quality Issue", "permission": "quality:write", "route": "/quality"},
        {"key": "create_po", "label": "Create Purchase Order", "permission": "supply_chain:write", "route": "/supply-chain"},
        {"key": "create_rma", "label": "Create RMA", "permission": "after_sales:write", "route": "/after-sales"},
        {"key": "upload_document", "label": "Upload Document", "permission": "documents:write", "route": "/collaboration"},
    ]
    quick_actions = [a for a in all_actions if can(a["permission"])]

    # Role-specific summary cards
    persona = _determine_dashboard_persona(current_user)
    role_summary: Dict[str, Any] = {"persona": persona}
    if persona == "customer":
        role_summary["milestones"] = [
            {"id": m.id, "title": m.title, "stage_gate": m.stage_gate, "due_date": m.due_date.isoformat(), "status": m.status}
            for m in db.query(Milestone).limit(6).all()
        ]
    elif persona == "production":
        role_summary["lines"] = [
            {"id": l.id, "code": l.code, "name": l.name, "capacity_per_hour": l.capacity_per_hour, "status": l.status}
            for l in db.query(ProductionLine).all()
        ]
    elif persona == "quality":
        role_summary["ncr_open"] = db.query(func.count(NCR.id)).filter(NCR.status != "closed").scalar() or 0
        role_summary["capa_open"] = db.query(func.count(CAPA.id)).filter(CAPA.status != "closed").scalar() or 0
        role_summary["audits_scheduled"] = db.query(func.count(Audit.id)).filter(Audit.status == "scheduled").scalar() or 0
        role_summary["certs_expiring"] = db.query(func.count(Certification.id)).filter(Certification.status == "expiring_soon").scalar() or 0
    elif persona == "supply_chain":
        role_summary["low_stock_items"] = db.query(func.count(Inventory.id)).filter(
            Inventory.quantity_on_hand <= Inventory.reorder_point
        ).scalar() or 0
        role_summary["suppliers_count"] = len(suppliers)
    elif persona == "service":
        role_summary["open_repairs"] = db.query(func.count(RepairCase.id)).filter(RepairCase.status != "completed").scalar() or 0
        role_summary["pending_warranty"] = db.query(func.count(WarrantyClaim.id)).filter(WarrantyClaim.warranty_status == "pending").scalar() or 0
        role_summary["spare_parts_count"] = db.query(func.count(SparePart.id)).scalar() or 0

    return {
        "persona": persona,
        "kpis": kpis,
        "charts": {
            "production_trends": production_trends,
            "quality_defect_trends": quality_defect_trends,
            "project_status_distribution": project_status_distribution,
            "delivery_performance": delivery_performance,
            "supply_chain_status": supply_chain_status,
        },
        "tables": {
            "recent_projects": recent_projects,
            "recent_production": recent_production,
            "open_quality_issues": open_quality_list,
            "pending_approvals": pending_approvals,
            "recent_shipments": recent_shipments,
            "latest_notifications": latest_notifications,
        },
        "quick_actions": quick_actions,
        "role_summary": role_summary,
    }
