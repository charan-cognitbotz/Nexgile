from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies.auth import require_permissions
from app.models.after_sales import EOLNotice, RMA, RepairCase, SparePart, WarrantyClaim
from app.models.auth import User
from app.models.program import CustomerAccount

router = APIRouter(prefix="/after-sales", tags=["After-Sales Service"])


class RMACreate(BaseModel):
    rma_number: str
    customer_account_id: int
    project_id: Optional[int] = None
    part_number: str
    serial_number: Optional[str] = None
    failure_reason: str
    quantity: int = Field(1, gt=0)


class RMAUpdate(BaseModel):
    status: str


class RepairCreate(BaseModel):
    case_number: str
    rma_id: int
    diagnosis: Optional[str] = None
    repair_action: Optional[str] = None
    quotation_amount: float = 0.0


class RepairUpdate(BaseModel):
    status: Optional[str] = None
    diagnosis: Optional[str] = None
    repair_action: Optional[str] = None
    customer_approved: Optional[str] = None
    outbound_tracking: Optional[str] = None


class WarrantyCreate(BaseModel):
    claim_number: str
    rma_id: Optional[int] = None
    customer_account_id: int
    part_number: str
    claim_amount: float = Field(..., ge=0)


class WarrantyUpdate(BaseModel):
    warranty_status: str


class SparePartCreate(BaseModel):
    part_number: str
    name: str
    compatible_projects: Optional[str] = None
    stock_qty: int = 0
    min_stock_qty: int = 5
    lead_time_days: int = 14
    unit_price: float = 0.0


class EOLCreate(BaseModel):
    notice_number: str
    part_number: str
    project_id: Optional[int] = None
    title: str
    announcement_date: date
    last_time_buy_date: Optional[date] = None
    end_of_support_date: Optional[date] = None
    replacement_part: Optional[str] = None


@router.get("/dashboard")
def get_service_dashboard(
    current_user: User = Depends(require_permissions("after_sales:read")),
    db: Session = Depends(get_db),
):
    rmas = db.query(RMA).all()
    repairs = db.query(RepairCase).all()
    claims = db.query(WarrantyClaim).all()
    spares = db.query(SparePart).all()
    completed_repairs = [r for r in repairs if r.turnaround_days is not None]
    avg_tat = round(sum(r.turnaround_days for r in completed_repairs) / len(completed_repairs), 1) if completed_repairs else 0.0

    return {
        "open_rmas": sum(1 for r in rmas if r.status != "closed"),
        "pending_repairs": sum(1 for r in repairs if r.status != "completed"),
        "completed_repairs": sum(1 for r in repairs if r.status == "completed"),
        "warranty_claims": len(claims),
        "spare_parts_available": sum(1 for s in spares if s.stock_qty > 0),
        "avg_turnaround_days": avg_tat,
    }


@router.get("/rmas")
def list_rmas(
    current_user: User = Depends(require_permissions("after_sales:read")),
    db: Session = Depends(get_db),
):
    customers = {c.id: c.name for c in db.query(CustomerAccount).all()}
    return [
        {
            "id": r.id,
            "rma_number": r.rma_number,
            "customer_name": customers.get(r.customer_account_id),
            "part_number": r.part_number,
            "serial_number": r.serial_number,
            "failure_reason": r.failure_reason,
            "quantity": r.quantity,
            "status": r.status,
            "received_date": r.received_date.isoformat() if r.received_date else None,
        }
        for r in db.query(RMA).order_by(RMA.id.desc()).all()
    ]


@router.post("/rmas", status_code=status.HTTP_201_CREATED)
def create_rma(
    payload: RMACreate,
    current_user: User = Depends(require_permissions("after_sales:write")),
    db: Session = Depends(get_db),
):
    if db.query(RMA).filter(RMA.rma_number == payload.rma_number).first():
        raise HTTPException(status_code=409, detail="RMA number already exists.")
    rma = RMA(**payload.model_dump(), received_date=date.today())
    db.add(rma)
    db.commit()
    db.refresh(rma)
    return {"id": rma.id, "rma_number": rma.rma_number}


@router.patch("/rmas/{rma_id}")
def update_rma(
    rma_id: int,
    payload: RMAUpdate,
    current_user: User = Depends(require_permissions("after_sales:write")),
    db: Session = Depends(get_db),
):
    rma = db.query(RMA).filter(RMA.id == rma_id).first()
    if not rma:
        raise HTTPException(status_code=404, detail="RMA not found.")
    rma.status = payload.status
    db.commit()
    return {"id": rma.id, "status": rma.status}


@router.get("/repairs")
def list_repairs(
    current_user: User = Depends(require_permissions("after_sales:read")),
    db: Session = Depends(get_db),
):
    return [
        {
            "id": r.id,
            "case_number": r.case_number,
            "rma_id": r.rma_id,
            "diagnosis": r.diagnosis,
            "repair_action": r.repair_action,
            "quotation_amount": r.quotation_amount,
            "customer_approved": r.customer_approved,
            "outbound_tracking": r.outbound_tracking,
            "status": r.status,
            "turnaround_days": r.turnaround_days,
        }
        for r in db.query(RepairCase).order_by(RepairCase.id.desc()).all()
    ]


@router.post("/repairs", status_code=status.HTTP_201_CREATED)
def create_repair(
    payload: RepairCreate,
    current_user: User = Depends(require_permissions("after_sales:write")),
    db: Session = Depends(get_db),
):
    rep = RepairCase(**payload.model_dump(), technician_id=current_user.id)
    db.add(rep)
    db.commit()
    db.refresh(rep)
    return {"id": rep.id, "case_number": rep.case_number}


@router.patch("/repairs/{repair_id}")
def update_repair(
    repair_id: int,
    payload: RepairUpdate,
    current_user: User = Depends(require_permissions("after_sales:write")),
    db: Session = Depends(get_db),
):
    rep = db.query(RepairCase).filter(RepairCase.id == repair_id).first()
    if not rep:
        raise HTTPException(status_code=404, detail="Repair case not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(rep, k, v)
    if payload.status == "completed":
        rep.completed_date = date.today()
    db.commit()
    return {"id": rep.id, "status": rep.status}


@router.get("/warranty-claims")
def list_warranty_claims(
    current_user: User = Depends(require_permissions("after_sales:read")),
    db: Session = Depends(get_db),
):
    return [
        {
            "id": w.id,
            "claim_number": w.claim_number,
            "part_number": w.part_number,
            "claim_amount": w.claim_amount,
            "warranty_status": w.warranty_status,
            "submitted_date": w.submitted_date.isoformat(),
        }
        for w in db.query(WarrantyClaim).order_by(WarrantyClaim.id.desc()).all()
    ]


@router.post("/warranty-claims", status_code=status.HTTP_201_CREATED)
def create_warranty_claim(
    payload: WarrantyCreate,
    current_user: User = Depends(require_permissions("after_sales:write")),
    db: Session = Depends(get_db),
):
    claim = WarrantyClaim(**payload.model_dump(), submitted_date=date.today())
    db.add(claim)
    db.commit()
    db.refresh(claim)
    return {"id": claim.id, "claim_number": claim.claim_number}


@router.patch("/warranty-claims/{claim_id}")
def update_warranty_claim(
    claim_id: int,
    payload: WarrantyUpdate,
    current_user: User = Depends(require_permissions("after_sales:write")),
    db: Session = Depends(get_db),
):
    claim = db.query(WarrantyClaim).filter(WarrantyClaim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=404, detail="Warranty claim not found.")
    claim.warranty_status = payload.warranty_status
    db.commit()
    return {"id": claim.id, "warranty_status": claim.warranty_status}


@router.get("/spare-parts")
def list_spare_parts(
    current_user: User = Depends(require_permissions("after_sales:read")),
    db: Session = Depends(get_db),
):
    return [
        {
            "id": s.id,
            "part_number": s.part_number,
            "name": s.name,
            "compatible_projects": s.compatible_projects,
            "stock_qty": s.stock_qty,
            "min_stock_qty": s.min_stock_qty,
            "lead_time_days": s.lead_time_days,
            "unit_price": s.unit_price,
            "status": s.status,
        }
        for s in db.query(SparePart).order_by(SparePart.part_number).all()
    ]


@router.post("/spare-parts", status_code=status.HTTP_201_CREATED)
def create_spare_part(
    payload: SparePartCreate,
    current_user: User = Depends(require_permissions("after_sales:write")),
    db: Session = Depends(get_db),
):
    sp = SparePart(**payload.model_dump())
    db.add(sp)
    db.commit()
    db.refresh(sp)
    return {"id": sp.id, "part_number": sp.part_number}


@router.get("/eol-notices")
def list_eol_notices(
    current_user: User = Depends(require_permissions("after_sales:read")),
    db: Session = Depends(get_db),
):
    return [
        {
            "id": e.id,
            "notice_number": e.notice_number,
            "part_number": e.part_number,
            "title": e.title,
            "announcement_date": e.announcement_date.isoformat(),
            "last_time_buy_date": e.last_time_buy_date.isoformat() if e.last_time_buy_date else None,
            "end_of_support_date": e.end_of_support_date.isoformat() if e.end_of_support_date else None,
            "replacement_part": e.replacement_part,
            "status": e.status,
        }
        for e in db.query(EOLNotice).order_by(EOLNotice.id.desc()).all()
    ]


@router.post("/eol-notices", status_code=status.HTTP_201_CREATED)
def create_eol_notice(
    payload: EOLCreate,
    current_user: User = Depends(require_permissions("after_sales:write")),
    db: Session = Depends(get_db),
):
    eol = EOLNotice(**payload.model_dump())
    db.add(eol)
    db.commit()
    db.refresh(eol)
    return {"id": eol.id, "notice_number": eol.notice_number}
