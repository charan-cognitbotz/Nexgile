from datetime import datetime, timezone
from sqlalchemy import Column, Date, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class QualityIssue(Base):
    __tablename__ = "quality_issues"

    id = Column(Integer, primary_key=True, index=True)
    issue_code = Column(String(60), unique=True, nullable=False, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    site_id = Column(Integer, ForeignKey("sites.id", ondelete="RESTRICT"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    severity = Column(String(20), nullable=False, default="medium")  # low | medium | high | critical
    status = Column(String(30), nullable=False, default="open", index=True)
    reported_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    detected_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class NCR(Base):
    __tablename__ = "ncrs"

    id = Column(Integer, primary_key=True, index=True)
    ncr_number = Column(String(60), unique=True, nullable=False, index=True)
    quality_issue_id = Column(
        Integer, ForeignKey("quality_issues.id", ondelete="SET NULL"), nullable=True, index=True
    )
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    work_order_id = Column(Integer, ForeignKey("work_orders.id", ondelete="SET NULL"), nullable=True, index=True)
    defect_type = Column(String(100), nullable=False)
    disposition = Column(String(40), nullable=False, default="rework")
    status = Column(String(30), nullable=False, default="open", index=True)
    root_cause_summary = Column(Text, nullable=True)
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class CAPA(Base):
    __tablename__ = "capas"

    id = Column(Integer, primary_key=True, index=True)
    capa_number = Column(String(60), unique=True, nullable=False, index=True)
    ncr_id = Column(Integer, ForeignKey("ncrs.id", ondelete="SET NULL"), nullable=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    methodology = Column(String(30), nullable=False, default="8d")  # 5_why | fishbone | 8d
    analysis_data = Column(JSON, nullable=True)
    corrective_action = Column(Text, nullable=True)
    preventive_action = Column(Text, nullable=True)
    status = Column(String(30), nullable=False, default="open", index=True)
    due_date = Column(Date, nullable=True)
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Audit(Base):
    __tablename__ = "audits"

    id = Column(Integer, primary_key=True, index=True)
    audit_code = Column(String(60), unique=True, nullable=False, index=True)
    title = Column(String(200), nullable=False)
    audit_type = Column(String(40), nullable=False, default="internal")  # internal | customer | iso | supplier
    site_id = Column(Integer, ForeignKey("sites.id", ondelete="RESTRICT"), nullable=False, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="SET NULL"), nullable=True, index=True)
    auditor_name = Column(String(150), nullable=False)
    scheduled_date = Column(Date, nullable=False)
    completed_date = Column(Date, nullable=True)
    score = Column(Float, nullable=True)
    findings_count = Column(Integer, nullable=False, default=0)
    status = Column(String(30), nullable=False, default="scheduled", index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Certification(Base):
    __tablename__ = "certifications"

    id = Column(Integer, primary_key=True, index=True)
    cert_number = Column(String(80), unique=True, nullable=False, index=True)
    name = Column(String(200), nullable=False)
    standard = Column(String(80), nullable=False, index=True)
    site_id = Column(Integer, ForeignKey("sites.id", ondelete="CASCADE"), nullable=False, index=True)
    issuing_body = Column(String(150), nullable=False)
    issue_date = Column(Date, nullable=False)
    expiry_date = Column(Date, nullable=False, index=True)
    status = Column(String(30), nullable=False, default="valid")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class SPCMeasurement(Base):
    __tablename__ = "spc_measurements"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    parameter_name = Column(String(120), nullable=False, index=True)
    measured_value = Column(Float, nullable=False)
    usl = Column(Float, nullable=False)
    lsl = Column(Float, nullable=False)
    recorded_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class CalibrationRecord(Base):
    __tablename__ = "calibration_records"

    id = Column(Integer, primary_key=True, index=True)
    equipment_code = Column(String(60), unique=True, nullable=False, index=True)
    equipment_name = Column(String(150), nullable=False)
    site_id = Column(Integer, ForeignKey("sites.id", ondelete="CASCADE"), nullable=False, index=True)
    last_calibrated = Column(Date, nullable=False)
    next_due = Column(Date, nullable=False)
    gage_rr_pct = Column(Float, nullable=True)
    status = Column(String(30), nullable=False, default="calibrated")
