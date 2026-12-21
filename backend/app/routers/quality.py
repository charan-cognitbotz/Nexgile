from datetime import date, timedelta
import math
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies.auth import require_permissions
from app.models.auth import User
from app.models.program import Project, Site
from app.models.quality import Audit, CAPA, CalibrationRecord, Certification, NCR, QualityIssue, SPCMeasurement

router = APIRouter(prefix="/quality", tags=["Quality & Compliance"])


class QualityIssueCreate(BaseModel):
    issue_code: str
    project_id: int
    site_id: int
    title: str
    severity: str = "medium"


class NCRCreate(BaseModel):
    ncr_number: str
    project_id: int
    quality_issue_id: Optional[int] = None
    work_order_id: Optional[int] = None
    defect_type: str
    disposition: str = "rework"
    root_cause_summary: Optional[str] = None


class NCRUpdate(BaseModel):
    status: Optional[str] = None
    disposition: Optional[str] = None
    root_cause_summary: Optional[str] = None


class CAPACreate(BaseModel):
    capa_number: str
    project_id: int
    ncr_id: Optional[int] = None
    title: str
    methodology: str = "8d"
    analysis_data: Optional[Dict[str, Any]] = None
    corrective_action: Optional[str] = None
    preventive_action: Optional[str] = None
    due_date: Optional[date] = None


class CAPAUpdate(BaseModel):
    status: Optional[str] = None
    analysis_data: Optional[Dict[str, Any]] = None
    corrective_action: Optional[str] = None
    preventive_action: Optional[str] = None


class CertCreate(BaseModel):
    cert_number: str
    name: str
    standard: str
    site_id: int
    issuing_body: str
    issue_date: date
    expiry_date: date


class AuditCreate(BaseModel):
    audit_code: str
    title: str
    audit_type: str = "internal"
    site_id: int
    auditor_name: str
    scheduled_date: date


class SPCMeasurementCreate(BaseModel):
    project_id: int
    parameter_name: str
    measured_value: float
    usl: float
    lsl: float


class CalibrationCreate(BaseModel):
    equipment_code: str
    equipment_name: str
    site_id: int
    last_calibrated: date
    next_due: date
    gage_rr_pct: Optional[float] = None


@router.get("/dashboard")
def get_quality_dashboard(
    current_user: User = Depends(require_permissions("quality:read")),
    db: Session = Depends(get_db),
):
    today = date.today()
    issues = db.query(QualityIssue).all()
    ncrs = db.query(NCR).all()
    capas = db.query(CAPA).all()
    audits = db.query(Audit).all()
    certs = db.query(Certification).all()

    return {
        "open_issues": sum(1 for i in issues if i.status != "closed"),
        "closed_issues": sum(1 for i in issues if i.status == "closed"),
        "open_ncrs": sum(1 for n in ncrs if n.status != "closed"),
        "open_capas": sum(1 for c in capas if c.status != "closed"),
        "pending_audits": sum(1 for a in audits if a.status in ("scheduled", "in_progress")),
        "expiring_certs": sum(1 for c in certs if c.expiry_date <= today + timedelta(days=30)),
    }


@router.get("/issues")
def list_issues(
    current_user: User = Depends(require_permissions("quality:read")),
    db: Session = Depends(get_db),
):
    return [
        {
            "id": q.id,
            "issue_code": q.issue_code,
            "project_id": q.project_id,
            "site_id": q.site_id,
            "title": q.title,
            "severity": q.severity,
            "status": q.status,
            "detected_at": q.detected_at.isoformat(),
        }
        for q in db.query(QualityIssue).order_by(QualityIssue.id.desc()).all()
    ]


@router.post("/issues", status_code=status.HTTP_201_CREATED)
def create_issue(
    payload: QualityIssueCreate,
    current_user: User = Depends(require_permissions("quality:write")),
    db: Session = Depends(get_db),
):
    qi = QualityIssue(**payload.model_dump(), reported_by_id=current_user.id)
    db.add(qi)
    db.commit()
    db.refresh(qi)
    return {"id": qi.id, "issue_code": qi.issue_code}


@router.get("/ncrs")
def list_ncrs(
    current_user: User = Depends(require_permissions("quality:read")),
    db: Session = Depends(get_db),
):
    return [
        {
            "id": n.id,
            "ncr_number": n.ncr_number,
            "project_id": n.project_id,
            "defect_type": n.defect_type,
            "disposition": n.disposition,
            "status": n.status,
            "root_cause_summary": n.root_cause_summary,
            "created_at": n.created_at.isoformat(),
        }
        for n in db.query(NCR).order_by(NCR.id.desc()).all()
    ]


@router.post("/ncrs", status_code=status.HTTP_201_CREATED)
def create_ncr(
    payload: NCRCreate,
    current_user: User = Depends(require_permissions("quality:write")),
    db: Session = Depends(get_db),
):
    if db.query(NCR).filter(NCR.ncr_number == payload.ncr_number).first():
        raise HTTPException(status_code=409, detail="NCR number already exists.")
    ncr = NCR(**payload.model_dump(), owner_id=current_user.id)
    db.add(ncr)
    db.commit()
    db.refresh(ncr)
    return {"id": ncr.id, "ncr_number": ncr.ncr_number}


@router.patch("/ncrs/{ncr_id}")
def update_ncr(
    ncr_id: int,
    payload: NCRUpdate,
    current_user: User = Depends(require_permissions("quality:write")),
    db: Session = Depends(get_db),
):
    ncr = db.query(NCR).filter(NCR.id == ncr_id).first()
    if not ncr:
        raise HTTPException(status_code=404, detail="NCR not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(ncr, k, v)
    db.commit()
    return {"id": ncr.id, "status": ncr.status}


@router.get("/capas")
def list_capas(
    current_user: User = Depends(require_permissions("quality:read")),
    db: Session = Depends(get_db),
):
    return [
        {
            "id": c.id,
            "capa_number": c.capa_number,
            "ncr_id": c.ncr_id,
            "project_id": c.project_id,
            "title": c.title,
            "methodology": c.methodology,
            "analysis_data": c.analysis_data,
            "corrective_action": c.corrective_action,
            "preventive_action": c.preventive_action,
            "status": c.status,
            "due_date": c.due_date.isoformat() if c.due_date else None,
        }
        for c in db.query(CAPA).order_by(CAPA.id.desc()).all()
    ]


@router.post("/capas", status_code=status.HTTP_201_CREATED)
def create_capa(
    payload: CAPACreate,
    current_user: User = Depends(require_permissions("quality:write")),
    db: Session = Depends(get_db),
):
    if db.query(CAPA).filter(CAPA.capa_number == payload.capa_number).first():
        raise HTTPException(status_code=409, detail="CAPA number already exists.")
    capa = CAPA(**payload.model_dump(), owner_id=current_user.id)
    db.add(capa)
    db.commit()
    db.refresh(capa)
    return {"id": capa.id, "capa_number": capa.capa_number}


@router.patch("/capas/{capa_id}")
def update_capa(
    capa_id: int,
    payload: CAPAUpdate,
    current_user: User = Depends(require_permissions("quality:write")),
    db: Session = Depends(get_db),
):
    capa = db.query(CAPA).filter(CAPA.id == capa_id).first()
    if not capa:
        raise HTTPException(status_code=404, detail="CAPA not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(capa, k, v)
    db.commit()
    return {"id": capa.id, "status": capa.status}


@router.get("/certifications")
def list_certifications(
    current_user: User = Depends(require_permissions("quality:read")),
    db: Session = Depends(get_db),
):
    today = date.today()
    sites = {s.id: s.name for s in db.query(Site).all()}
    return [
        {
            "id": c.id,
            "cert_number": c.cert_number,
            "name": c.name,
            "standard": c.standard,
            "site_name": sites.get(c.site_id),
            "issuing_body": c.issuing_body,
            "issue_date": c.issue_date.isoformat(),
            "expiry_date": c.expiry_date.isoformat(),
            "days_until_expiry": (c.expiry_date - today).days,
            "status": "expired" if c.expiry_date < today else ("expiring_soon" if (c.expiry_date - today).days <= 30 else "valid"),
        }
        for c in db.query(Certification).order_by(Certification.expiry_date.asc()).all()
    ]


@router.post("/certifications", status_code=status.HTTP_201_CREATED)
def create_certification(
    payload: CertCreate,
    current_user: User = Depends(require_permissions("quality:write")),
    db: Session = Depends(get_db),
):
    cert = Certification(**payload.model_dump())
    db.add(cert)
    db.commit()
    db.refresh(cert)
    return {"id": cert.id, "cert_number": cert.cert_number}


@router.get("/audits")
def list_audits(
    current_user: User = Depends(require_permissions("quality:read")),
    db: Session = Depends(get_db),
):
    sites = {s.id: s.name for s in db.query(Site).all()}
    return [
        {
            "id": a.id,
            "audit_code": a.audit_code,
            "title": a.title,
            "audit_type": a.audit_type,
            "site_name": sites.get(a.site_id),
            "auditor_name": a.auditor_name,
            "scheduled_date": a.scheduled_date.isoformat(),
            "score": a.score,
            "findings_count": a.findings_count,
            "status": a.status,
        }
        for a in db.query(Audit).order_by(Audit.scheduled_date.desc()).all()
    ]


@router.post("/audits", status_code=status.HTTP_201_CREATED)
def create_audit(
    payload: AuditCreate,
    current_user: User = Depends(require_permissions("quality:write")),
    db: Session = Depends(get_db),
):
    audit = Audit(**payload.model_dump())
    db.add(audit)
    db.commit()
    db.refresh(audit)
    return {"id": audit.id, "audit_code": audit.audit_code}


@router.get("/calibrations")
def list_calibrations(
    current_user: User = Depends(require_permissions("quality:read")),
    db: Session = Depends(get_db),
):
    sites = {s.id: s.name for s in db.query(Site).all()}
    return [
        {
            "id": c.id,
            "equipment_code": c.equipment_code,
            "equipment_name": c.equipment_name,
            "site_name": sites.get(c.site_id),
            "last_calibrated": c.last_calibrated.isoformat(),
            "next_due": c.next_due.isoformat(),
            "gage_rr_pct": c.gage_rr_pct,
            "status": c.status,
        }
        for c in db.query(CalibrationRecord).all()
    ]


@router.post("/calibrations", status_code=status.HTTP_201_CREATED)
def create_calibration(
    payload: CalibrationCreate,
    current_user: User = Depends(require_permissions("quality:write")),
    db: Session = Depends(get_db),
):
    rec = CalibrationRecord(**payload.model_dump())
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return {"id": rec.id}


@router.get("/spc")
def get_spc_analytics(
    parameter_name: Optional[str] = Query(None),
    current_user: User = Depends(require_permissions("quality:read")),
    db: Session = Depends(get_db),
):
    q = db.query(SPCMeasurement).order_by(SPCMeasurement.recorded_at.asc())
    if parameter_name:
        q = q.filter(SPCMeasurement.parameter_name == parameter_name)
    points = q.all()
    if not points:
        return {"points": [], "stats": None}

    values = [p.measured_value for p in points]
    mean = sum(values) / len(values)
    variance = sum((v - mean) ** 2 for v in values) / max(1, len(values) - 1) if len(values) > 1 else 0.0
    std_dev = math.sqrt(variance)
    usl = points[-1].usl
    lsl = points[-1].lsl
    ucl = mean + 3 * std_dev
    lcl = mean - 3 * std_dev

    cp = round((usl - lsl) / (6 * std_dev), 3) if std_dev > 0 else None
    cpk = round(min((usl - mean) / (3 * std_dev), (mean - lsl) / (3 * std_dev)), 3) if std_dev > 0 else None

    return {
        "stats": {
            "parameter_name": points[-1].parameter_name,
            "count": len(values),
            "mean": round(mean, 4),
            "std_dev": round(std_dev, 4),
            "usl": usl,
            "lsl": lsl,
            "ucl": round(ucl, 4),
            "lcl": round(lcl, 4),
            "cp": cp,
            "cpk": cpk,
            "out_of_control_count": sum(1 for v in values if v > ucl or v < lcl or v > usl or v < lsl),
        },
        "points": [
            {
                "id": p.id,
                "parameter_name": p.parameter_name,
                "value": p.measured_value,
                "usl": p.usl,
                "lsl": p.lsl,
                "ucl": round(ucl, 4),
                "lcl": round(lcl, 4),
                "out_of_control": p.measured_value > ucl or p.measured_value < lcl or p.measured_value > usl or p.measured_value < lsl,
                "recorded_at": p.recorded_at.isoformat(),
            }
            for p in points
        ],
    }


@router.post("/spc", status_code=status.HTTP_201_CREATED)
def add_spc_measurement(
    payload: SPCMeasurementCreate,
    current_user: User = Depends(require_permissions("quality:write")),
    db: Session = Depends(get_db),
):
    if payload.usl <= payload.lsl:
        raise HTTPException(status_code=400, detail="USL must be greater than LSL.")
    m = SPCMeasurement(**payload.model_dump())
    db.add(m)
    db.commit()
    db.refresh(m)
    return {"id": m.id}
