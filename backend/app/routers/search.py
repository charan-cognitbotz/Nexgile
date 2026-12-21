from typing import Dict, List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies.auth import get_current_user, get_user_permission_codes
from app.models.after_sales import RMA, SparePart
from app.models.auth import User
from app.models.collaboration import Document
from app.models.program import Program, Project, WorkOrder
from app.models.quality import QualityIssue
from app.models.supply_chain import Inventory, PurchaseOrder, Shipment, Supplier

router = APIRouter(prefix="/search", tags=["Global Search"])


@router.get("")
def global_search(
    q: str = Query(..., min_length=1),
    category: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Permission-aware global search across core FactoryIQ entities."""
    term = f"%{q.strip()}%"
    perms = get_user_permission_codes(current_user)
    is_admin = current_user.role and current_user.role.name == "Administrator"

    def can(perm: str) -> bool:
        return is_admin or perm in perms

    def want(cat: str) -> bool:
        return not category or category == "all" or category == cat

    results: List[Dict] = []

    if can("projects:read") and want("projects"):
        for p in db.query(Project).filter(or_(Project.code.ilike(term), Project.name.ilike(term))).limit(5).all():
            results.append({"category": "projects", "id": p.id, "title": f"{p.code} – {p.name}", "subtitle": f"Stage: {p.npi_stage.upper()} | Status: {p.status}", "route": "/projects"})

    if can("projects:read") and want("programs"):
        for prg in db.query(Program).filter(or_(Program.code.ilike(term), Program.name.ilike(term))).limit(5).all():
            results.append({"category": "programs", "id": prg.id, "title": f"{prg.code} – {prg.name}", "subtitle": f"Health: {prg.health_status}", "route": "/projects"})

    if is_admin and want("users"):
        for u in db.query(User).filter(or_(User.full_name.ilike(term), User.email.ilike(term))).limit(5).all():
            results.append({"category": "users", "id": u.id, "title": u.full_name, "subtitle": u.email, "route": "/users"})

    if can("documents:read") and want("documents"):
        for d in db.query(Document).filter(or_(Document.doc_number.ilike(term), Document.title.ilike(term))).limit(5).all():
            results.append({"category": "documents", "id": d.id, "title": f"{d.doc_number} – {d.title}", "subtitle": f"Category: {d.category} | {d.approval_status}", "route": "/collaboration"})

    if can("quality:read") and want("quality"):
        for qi in db.query(QualityIssue).filter(or_(QualityIssue.issue_code.ilike(term), QualityIssue.title.ilike(term))).limit(5).all():
            results.append({"category": "quality", "id": qi.id, "title": f"{qi.issue_code} – {qi.title}", "subtitle": f"Severity: {qi.severity} | {qi.status}", "route": "/quality"})

    if can("supply_chain:read") and want("suppliers"):
        for s in db.query(Supplier).filter(or_(Supplier.code.ilike(term), Supplier.name.ilike(term))).limit(5).all():
            results.append({"category": "suppliers", "id": s.id, "title": f"{s.code} – {s.name}", "subtitle": f"OTD: {s.on_time_delivery_pct}%", "route": "/supply-chain"})

    if can("supply_chain:read") and want("purchase_orders"):
        for po in db.query(PurchaseOrder).filter(PurchaseOrder.po_number.ilike(term)).limit(5).all():
            results.append({"category": "purchase_orders", "id": po.id, "title": po.po_number, "subtitle": f"Status: {po.status} | ${po.total_amount:,.2f}", "route": "/supply-chain"})

    if can("supply_chain:read") and want("shipments"):
        for sh in db.query(Shipment).filter(or_(Shipment.tracking_number.ilike(term), Shipment.carrier.ilike(term))).limit(5).all():
            results.append({"category": "shipments", "id": sh.id, "title": sh.tracking_number, "subtitle": f"{sh.carrier}: {sh.origin} -> {sh.destination}", "route": "/supply-chain"})

    if can("supply_chain:read") and want("inventory"):
        for inv in db.query(Inventory).filter(or_(Inventory.part_number.ilike(term), Inventory.part_name.ilike(term))).limit(5).all():
            results.append({"category": "inventory", "id": inv.id, "title": f"{inv.part_number} – {inv.part_name}", "subtitle": f"On hand: {inv.quantity_on_hand}", "route": "/supply-chain"})

    if can("after_sales:read") and want("rma"):
        for r in db.query(RMA).filter(or_(RMA.rma_number.ilike(term), RMA.part_number.ilike(term))).limit(5).all():
            results.append({"category": "rma", "id": r.id, "title": f"{r.rma_number} ({r.part_number})", "subtitle": f"Status: {r.status}", "route": "/after-sales"})

    if can("projects:read") and want("work_orders"):
        for wo in db.query(WorkOrder).filter(or_(WorkOrder.wo_number.ilike(term), WorkOrder.part_number.ilike(term))).limit(5).all():
            results.append({"category": "work_orders", "id": wo.id, "title": f"{wo.wo_number} ({wo.part_number})", "subtitle": f"Qty: {wo.quantity_completed}/{wo.quantity_planned}", "route": "/projects"})

    if can("after_sales:read") and want("spare_parts"):
        for sp in db.query(SparePart).filter(or_(SparePart.part_number.ilike(term), SparePart.name.ilike(term))).limit(5).all():
            results.append({"category": "spare_parts", "id": sp.id, "title": f"{sp.part_number} – {sp.name}", "subtitle": f"Stock: {sp.stock_qty}", "route": "/after-sales"})

    return {"query": q, "count": len(results), "results": results}
