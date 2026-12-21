import csv
from datetime import datetime, timezone
import io
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies.auth import require_permissions
from app.models.after_sales import RMA, RepairCase
from app.models.auth import User
from app.models.collaboration import Report
from app.models.production import ProductionRecord
from app.models.program import Program, Project, WorkOrder
from app.models.quality import CAPA, NCR, QualityIssue
from app.models.supply_chain import Forecast, Inventory, PurchaseOrder, Shipment, Supplier

router = APIRouter(prefix="/analytics", tags=["Analytics & Reporting"])


class ReportCreate(BaseModel):
    name: str
    report_type: str
    filters: Optional[Dict[str, Any]] = None
    is_shared: bool = False


def _build_minimal_pdf(title: str, lines: List[str]) -> bytes:
    """Generate a valid single-page PDF document using pure Python."""
    safe_lines = [title] + lines[:35]
    text_cmds = ["BT", "/F1 11 Tf", "50 760 Td", "15 TL"]
    for idx, line in enumerate(safe_lines):
        escaped = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        if idx == 0:
            text_cmds.append(f"({escaped}) Tj")
        else:
            text_cmds.append(f"T* ({escaped}) Tj")
    text_cmds.append("ET")
    stream_bytes = "\n".join(text_cmds).encode("latin-1", errors="replace")

    objs = []
    objs.append(b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n")
    objs.append(b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n")
    objs.append(b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj\n")
    objs.append(f"4 0 obj << /Length {len(stream_bytes)} >> stream\n".encode() + stream_bytes + b"\nendstream endobj\n")
    objs.append(b"5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n")

    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for obj in objs:
        offsets.append(len(out))
        out.extend(obj)
    xref_pos = len(out)
    out.extend(f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode())
    for off in offsets:
        out.extend(f"{off:010d} 00000 n \n".encode())
    out.extend(f"trailer << /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode())
    return bytes(out)


@router.get("/executive")
def get_executive_analytics(
    program_id: Optional[int] = Query(None),
    current_user: User = Depends(require_permissions("analytics:read")),
    db: Session = Depends(get_db),
):
    proj_q = db.query(Project)
    if program_id:
        proj_q = proj_q.filter(Project.program_id == program_id)
    projects = proj_q.all()
    suppliers = db.query(Supplier).all()
    prod_records = db.query(ProductionRecord).all()
    rmas = db.query(RMA).all()
    ncrs = db.query(NCR).all()
    capas = db.query(CAPA).all()

    avg_otd = round(sum(s.on_time_delivery_pct for s in suppliers) / len(suppliers), 1) if suppliers else 0.0
    avg_yield = round(sum(r.yield_pct for r in prod_records) / len(prod_records), 1) if prod_records else 0.0
    avg_oee = round(sum(r.oee_pct for r in prod_records) / len(prod_records), 1) if prod_records else 0.0

    # Rule-based risk indicators (explicitly marked as rule-based, not ML)
    risk_indicators = []
    for p in projects:
        if p.health_status in ("amber", "red") or p.status in ("delayed", "at_risk"):
            risk_indicators.append({
                "type": "Project Delay / Risk",
                "entity": f"{p.code} – {p.name}",
                "severity": "high" if p.health_status == "red" else "medium",
                "rule": "health_status in (amber, red) or status in (delayed, at_risk)",
                "is_rule_based": True,
            })
    for inv in db.query(Inventory).filter(Inventory.quantity_on_hand <= Inventory.reorder_point).all():
        risk_indicators.append({
            "type": "Inventory Shortage",
            "entity": f"{inv.part_number} ({inv.quantity_on_hand}/{inv.reorder_point})",
            "severity": "high" if inv.quantity_on_hand < inv.safety_stock else "medium",
            "rule": "quantity_on_hand <= reorder_point",
            "is_rule_based": True,
        })
    for sh in db.query(Shipment).filter(Shipment.status.in_(["customs_hold", "delayed"])).all():
        risk_indicators.append({
            "type": "Delivery Disruption",
            "entity": f"{sh.tracking_number} ({sh.status})",
            "severity": "high",
            "rule": "shipment.status in (customs_hold, delayed)",
            "is_rule_based": True,
        })
    for fc in db.query(Forecast).filter((Forecast.deviation_pct > 15) | (Forecast.deviation_pct < -15)).all():
        risk_indicators.append({
            "type": "Forecast Deviation",
            "entity": f"{fc.part_number} ({fc.period_month}: {fc.deviation_pct}%)",
            "severity": "medium",
            "rule": "|deviation_pct| > 15%",
            "is_rule_based": True,
        })

    return {
        "summary": {
            "programs_count": db.query(Program).count(),
            "projects_count": len(projects),
            "on_time_delivery_pct": avg_otd,
            "production_yield_pct": avg_yield,
            "oee_pct": avg_oee,
            "open_ncrs": sum(1 for n in ncrs if n.status != "closed"),
            "open_capas": sum(1 for c in capas if c.status != "closed"),
            "open_rmas": sum(1 for r in rmas if r.status != "closed"),
        },
        "risk_indicators": risk_indicators,
        "programs": [{"id": p.id, "code": p.code, "name": p.name} for p in db.query(Program).all()],
    }


@router.get("/reports")
def list_reports(
    current_user: User = Depends(require_permissions("analytics:read")),
    db: Session = Depends(get_db),
):
    return [
        {
            "id": r.id,
            "name": r.name,
            "report_type": r.report_type,
            "filters": r.filters,
            "is_shared": r.is_shared,
            "last_run_at": r.last_run_at.isoformat() if r.last_run_at else None,
            "created_at": r.created_at.isoformat(),
        }
        for r in db.query(Report).order_by(Report.id.desc()).all()
    ]


@router.post("/reports", status_code=status.HTTP_201_CREATED)
def create_report(
    payload: ReportCreate,
    current_user: User = Depends(require_permissions("analytics:read")),
    db: Session = Depends(get_db),
):
    rep = Report(
        **payload.model_dump(),
        created_by_id=current_user.id,
        last_run_at=datetime.now(timezone.utc),
    )
    db.add(rep)
    db.commit()
    db.refresh(rep)
    return {"id": rep.id, "name": rep.name}


@router.get("/export")
def export_analytics_report(
    report_type: str = Query("executive"),
    format: str = Query("csv", pattern="^(csv|pdf)$"),
    current_user: User = Depends(require_permissions("analytics:read")),
    db: Session = Depends(get_db),
):
    projects = db.query(Project).all()
    if format == "csv":
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["Code", "Name", "Stage", "Status", "Health", "Progress%"])
        for p in projects:
            writer.writerow([p.code, p.name, p.npi_stage, p.status, p.health_status, p.progress_pct])
        buf.seek(0)
        return StreamingResponse(
            iter([buf.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=factoryiq_{report_type}.csv"},
        )

    lines = [f"{p.code} | {p.name} | {p.npi_stage.upper()} | {p.status} | {p.progress_pct}%" for p in projects]
    pdf_bytes = _build_minimal_pdf(f"NEXGILE FactoryIQ - {report_type.title()} Report", lines)
    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=factoryiq_{report_type}.pdf"},
    )
