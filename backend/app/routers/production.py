import csv
import io
from datetime import date
from typing import Dict, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies.auth import get_current_user, require_permissions
from app.models.auth import User
from app.models.production import InlineInspection, ProductionLine, ProductionRecord
from app.models.program import Site, WorkOrder

router = APIRouter(prefix="/production", tags=["Production Visibility"])


class LineCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=50)
    name: str
    site_id: int
    capacity_per_hour: int = Field(..., gt=0)
    status: str = "operational"


class LineUpdate(BaseModel):
    status: str
    capacity_per_hour: Optional[int] = None


class ProductionRecordCreate(BaseModel):
    work_order_id: int
    production_line_id: int
    record_date: date
    shift: str = "A"
    planned_qty: int = Field(..., ge=0)
    actual_qty: int = Field(..., ge=0)
    wip_qty: int = Field(0, ge=0)
    good_qty: int = Field(..., ge=0)
    rework_qty: int = Field(0, ge=0)
    scrap_qty: int = Field(0, ge=0)
    oee_pct: float = 85.0


class InspectionCreate(BaseModel):
    work_order_id: int
    production_line_id: int
    inspection_type: str = "AOI"
    station: str
    units_inspected: int = Field(..., gt=0)
    defect_count: int = Field(0, ge=0)
    defect_category: Optional[str] = None
    defect_mode: Optional[str] = None


@router.get("/dashboard")
def get_production_dashboard(
    current_user: User = Depends(require_permissions("production:read")),
    db: Session = Depends(get_db),
):
    wo_q = db.query(WorkOrder)
    if current_user.user_type == "customer" and current_user.project_access:
        proj_ids = [pa.project_id for pa in current_user.project_access]
        wo_q = wo_q.filter(WorkOrder.project_id.in_(proj_ids))

    work_orders = wo_q.all()
    wo_ids = [w.id for w in work_orders]

    rec_q = db.query(ProductionRecord)
    if current_user.user_type == "customer" and wo_ids:
        rec_q = rec_q.filter(ProductionRecord.work_order_id.in_(wo_ids))
    records = rec_q.order_by(ProductionRecord.record_date.asc()).all()

    lines = db.query(ProductionLine).all()
    total_planned = sum(r.planned_qty for r in records)
    total_actual = sum(r.actual_qty for r in records)
    total_wip = sum(r.wip_qty for r in records[-5:]) if records else 0
    total_rework = sum(r.rework_qty for r in records)
    avg_yield = round(sum(r.yield_pct for r in records) / len(records), 1) if records else 0.0

    shift_map: Dict[str, Dict] = {}
    for r in records:
        s = shift_map.setdefault(r.shift, {"shift": f"Shift {r.shift}", "planned": 0, "actual": 0, "yield_sum": 0.0, "count": 0})
        s["planned"] += r.planned_qty
        s["actual"] += r.actual_qty
        s["yield_sum"] += r.yield_pct
        s["count"] += 1
    shift_performance = [
        {
            "shift": v["shift"],
            "planned": v["planned"],
            "actual": v["actual"],
            "avg_yield": round(v["yield_sum"] / v["count"], 1),
        }
        for v in shift_map.values()
    ]

    return {
        "kpis": {
            "total_orders": len(work_orders),
            "active_orders": sum(1 for w in work_orders if w.status == "in_progress"),
            "completed_orders": sum(1 for w in work_orders if w.status == "completed"),
            "planned_output": total_planned,
            "actual_output": total_actual,
            "avg_yield": avg_yield,
            "total_rework": total_rework,
            "current_wip": total_wip,
            "active_lines": sum(1 for l in lines if l.status in ("operational", "running")),
        },
        "shift_performance": shift_performance,
    }


@router.get("/lines")
def list_lines(
    current_user: User = Depends(require_permissions("production:read")),
    db: Session = Depends(get_db),
):
    sites = {s.id: s.name for s in db.query(Site).all()}
    lines = db.query(ProductionLine).all()
    return [
        {
            "id": l.id,
            "code": l.code,
            "name": l.name,
            "site_id": l.site_id,
            "site_name": sites.get(l.site_id),
            "capacity_per_hour": l.capacity_per_hour,
            "status": l.status,
        }
        for l in lines
    ]


@router.post("/lines", status_code=status.HTTP_201_CREATED)
def create_line(
    payload: LineCreate,
    current_user: User = Depends(require_permissions("production:write")),
    db: Session = Depends(get_db),
):
    if db.query(ProductionLine).filter(ProductionLine.code == payload.code).first():
        raise HTTPException(status_code=409, detail="Production line code already exists.")
    line = ProductionLine(**payload.model_dump())
    db.add(line)
    db.commit()
    db.refresh(line)
    return {"id": line.id, "code": line.code}


@router.patch("/lines/{line_id}")
def update_line(
    line_id: int,
    payload: LineUpdate,
    current_user: User = Depends(require_permissions("production:write")),
    db: Session = Depends(get_db),
):
    line = db.query(ProductionLine).filter(ProductionLine.id == line_id).first()
    if not line:
        raise HTTPException(status_code=404, detail="Line not found.")
    line.status = payload.status
    if payload.capacity_per_hour is not None:
        line.capacity_per_hour = payload.capacity_per_hour
    db.commit()
    return {"id": line.id, "status": line.status}


@router.get("/records")
def list_production_records(
    current_user: User = Depends(require_permissions("production:read")),
    db: Session = Depends(get_db),
):
    lines = {l.id: l.name for l in db.query(ProductionLine).all()}
    wos = {w.id: w.wo_number for w in db.query(WorkOrder).all()}
    q = db.query(ProductionRecord)
    if current_user.user_type == "customer" and current_user.project_access:
        proj_ids = [pa.project_id for pa in current_user.project_access]
        cust_wo_ids = [w.id for w in db.query(WorkOrder).filter(WorkOrder.project_id.in_(proj_ids)).all()]
        q = q.filter(ProductionRecord.work_order_id.in_(cust_wo_ids))

    return [
        {
            "id": r.id,
            "work_order_id": r.work_order_id,
            "wo_number": wos.get(r.work_order_id),
            "production_line_id": r.production_line_id,
            "line_name": lines.get(r.production_line_id),
            "record_date": r.record_date.isoformat(),
            "shift": r.shift,
            "planned_qty": r.planned_qty,
            "actual_qty": r.actual_qty,
            "wip_qty": r.wip_qty,
            "good_qty": r.good_qty,
            "rework_qty": r.rework_qty,
            "scrap_qty": r.scrap_qty,
            "yield_pct": r.yield_pct,
            "oee_pct": r.oee_pct,
            "is_sample_data": r.is_sample_data,
        }
        for r in q.order_by(ProductionRecord.record_date.desc()).all()
    ]


@router.post("/records", status_code=status.HTTP_201_CREATED)
def create_production_record(
    payload: ProductionRecordCreate,
    current_user: User = Depends(require_permissions("production:write")),
    db: Session = Depends(get_db),
):
    yield_pct = round((payload.good_qty / payload.actual_qty) * 100.0, 2) if payload.actual_qty > 0 else 0.0
    rec = ProductionRecord(
        **payload.model_dump(),
        yield_pct=yield_pct,
        is_sample_data=False,
    )
    db.add(rec)
    wo = db.query(WorkOrder).filter(WorkOrder.id == payload.work_order_id).first()
    if wo:
        wo.quantity_completed = (wo.quantity_completed or 0) + payload.good_qty
        if wo.quantity_completed >= wo.quantity_planned:
            wo.status = "completed"
    db.commit()
    db.refresh(rec)
    return {"id": rec.id, "yield_pct": rec.yield_pct}


@router.get("/inspections")
def list_inspections(
    current_user: User = Depends(require_permissions("production:read")),
    db: Session = Depends(get_db),
):
    items = db.query(InlineInspection).order_by(InlineInspection.inspected_at.desc()).all()
    pareto: Dict[str, int] = {}
    for item in items:
        if item.defect_category:
            pareto[item.defect_category] = pareto.get(item.defect_category, 0) + item.defect_count
    pareto_list = sorted(
        [{"category": k, "defects": v} for k, v in pareto.items()],
        key=lambda x: x["defects"],
        reverse=True,
    )
    return {
        "items": [
            {
                "id": i.id,
                "work_order_id": i.work_order_id,
                "production_line_id": i.production_line_id,
                "inspection_type": i.inspection_type,
                "station": i.station,
                "units_inspected": i.units_inspected,
                "defect_count": i.defect_count,
                "defect_category": i.defect_category,
                "defect_mode": i.defect_mode,
                "inspected_at": i.inspected_at.isoformat(),
            }
            for i in items
        ],
        "pareto": pareto_list,
    }


@router.post("/inspections", status_code=status.HTTP_201_CREATED)
def create_inspection(
    payload: InspectionCreate,
    current_user: User = Depends(require_permissions("production:write")),
    db: Session = Depends(get_db),
):
    insp = InlineInspection(**payload.model_dump())
    db.add(insp)
    db.commit()
    db.refresh(insp)
    return {"id": insp.id}


@router.get("/capacity")
def get_capacity_summary(
    current_user: User = Depends(require_permissions("production:read")),
    db: Session = Depends(get_db),
):
    lines = db.query(ProductionLine).all()
    sites = {s.id: s.name for s in db.query(Site).all()}
    result = []
    for l in lines:
        daily_cap = l.capacity_per_hour * 16  # 2x 8-hour shifts
        recs = db.query(ProductionRecord).filter(ProductionRecord.production_line_id == l.id).all()
        avg_actual = round(sum(r.actual_qty for r in recs) / len(recs), 1) if recs else 0
        util_pct = round(min(100.0, (avg_actual / daily_cap) * 100.0), 1) if daily_cap > 0 else 0.0
        result.append({
            "line_id": l.id,
            "code": l.code,
            "name": l.name,
            "site_name": sites.get(l.site_id),
            "daily_capacity": daily_cap,
            "avg_daily_output": avg_actual,
            "utilization_pct": util_pct,
            "available_capacity": max(0, int(daily_cap - avg_actual)),
            "status": l.status,
        })
    return result


@router.get("/export")
def export_production(
    format: str = Query("csv", pattern="^(csv)$"),
    current_user: User = Depends(require_permissions("production:read")),
    db: Session = Depends(get_db),
):
    records = db.query(ProductionRecord).order_by(ProductionRecord.record_date.desc()).all()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["ID", "WorkOrderID", "LineID", "Date", "Shift", "Planned", "Actual", "Good", "Rework", "Scrap", "Yield%", "OEE%", "Sample"])
    for r in records:
        writer.writerow([r.id, r.work_order_id, r.production_line_id, r.record_date.isoformat(), r.shift, r.planned_qty, r.actual_qty, r.good_qty, r.rework_qty, r.scrap_qty, r.yield_pct, r.oee_pct, r.is_sample_data])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=production_report.csv"},
    )
