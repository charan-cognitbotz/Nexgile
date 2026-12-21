from datetime import date, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies.auth import get_current_user
from app.models.auth import User
from app.models.collaboration import Document, Notification
from app.models.program import Milestone
from app.models.quality import Certification, QualityIssue
from app.models.supply_chain import Inventory, Shipment

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("")
def list_notifications(
    category: Optional[str] = Query(None),
    unread_only: bool = Query(False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Notification).filter(Notification.user_id == current_user.id)
    if category and category != "all":
        query = query.filter(Notification.category == category)
    if unread_only:
        query = query.filter(Notification.is_read.is_(False))

    items = query.order_by(Notification.created_at.desc()).limit(50).all()
    unread_count = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id, Notification.is_read.is_(False))
        .count()
    )

    return {
        "unread_count": unread_count,
        "items": [
            {
                "id": n.id,
                "title": n.title,
                "message": n.message,
                "category": n.category,
                "severity": n.severity,
                "entity_type": n.entity_type,
                "entity_id": n.entity_id,
                "is_read": n.is_read,
                "created_at": n.created_at.isoformat(),
            }
            for n in items
        ],
    }


@router.patch("/{notification_id}/read")
def mark_notification_read(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    notif = (
        db.query(Notification)
        .filter(Notification.id == notification_id, Notification.user_id == current_user.id)
        .first()
    )
    if not notif:
        raise HTTPException(status_code=404, detail="Notification not found.")
    notif.is_read = True
    db.commit()
    return {"id": notif.id, "is_read": True}


@router.post("/read-all")
def mark_all_read(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.query(Notification).filter(
        Notification.user_id == current_user.id, Notification.is_read.is_(False)
    ).update({"is_read": True})
    db.commit()
    return {"message": "All notifications marked as read."}


@router.post("/check-triggers")
def evaluate_notification_triggers(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Evaluate operational triggers (delays, quality, approvals, certs, shipments, inventory)."""
    created = 0
    today = date.today()

    def _add_if_missing(title: str, message: str, category: str, severity: str, etype: str, eid: int):
        nonlocal created
        exists = (
            db.query(Notification)
            .filter(
                Notification.user_id == current_user.id,
                Notification.category == category,
                Notification.entity_type == etype,
                Notification.entity_id == eid,
            )
            .first()
        )
        if not exists:
            db.add(Notification(
                user_id=current_user.id,
                title=title,
                message=message,
                category=category,
                severity=severity,
                entity_type=etype,
                entity_id=eid,
            ))
            created += 1

    for m in db.query(Milestone).filter(Milestone.status == "delayed").all():
        _add_if_missing("Project Delay Alert", f"Milestone '{m.title}' is delayed.", "project_delay", "warning", "milestone", m.id)

    for q in db.query(QualityIssue).filter(QualityIssue.severity.in_(["high", "critical"]), QualityIssue.status != "closed").all():
        _add_if_missing("Quality Issue Alert", f"{q.issue_code}: {q.title}", "quality_issue", "critical", "quality_issue", q.id)

    for d in db.query(Document).filter(Document.approval_status == "in_review").all():
        _add_if_missing("Pending Document Approval", f"{d.doc_number} ({d.title}) awaits approval.", "pending_approval", "info", "document", d.id)

    for c in db.query(Certification).filter(Certification.expiry_date <= today + timedelta(days=30)).all():
        _add_if_missing("Certification Expiry", f"{c.name} expires on {c.expiry_date.isoformat()}.", "certification_expiry", "warning", "certification", c.id)

    for s in db.query(Shipment).filter(Shipment.status.in_(["customs_hold", "delayed"])).all():
        _add_if_missing("Shipment Exception", f"Shipment {s.tracking_number} status: {s.status}.", "shipment_exception", "warning", "shipment", s.id)

    for inv in db.query(Inventory).filter(Inventory.quantity_on_hand <= Inventory.reorder_point).all():
        _add_if_missing("Low Inventory Alert", f"{inv.part_number} is at {inv.quantity_on_hand} (reorder point: {inv.reorder_point}).", "inventory_alert", "warning", "inventory", inv.id)

    db.commit()
    return {"created": created}
