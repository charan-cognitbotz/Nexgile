from datetime import datetime, timezone
from sqlalchemy import Column, Date, DateTime, Float, ForeignKey, Integer, String, Text
from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class RMA(Base):
    __tablename__ = "rmas"

    id = Column(Integer, primary_key=True, index=True)
    rma_number = Column(String(60), unique=True, nullable=False, index=True)
    customer_account_id = Column(
        Integer, ForeignKey("customer_accounts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="SET NULL"), nullable=True, index=True)
    part_number = Column(String(80), nullable=False, index=True)
    serial_number = Column(String(100), nullable=True)
    failure_reason = Column(Text, nullable=False)
    quantity = Column(Integer, nullable=False, default=1)
    status = Column(String(30), nullable=False, default="requested", index=True)
    received_date = Column(Date, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class RepairCase(Base):
    __tablename__ = "repair_cases"

    id = Column(Integer, primary_key=True, index=True)
    case_number = Column(String(60), unique=True, nullable=False, index=True)
    rma_id = Column(Integer, ForeignKey("rmas.id", ondelete="CASCADE"), nullable=False, index=True)
    technician_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    diagnosis = Column(Text, nullable=True)
    repair_action = Column(Text, nullable=True)
    quotation_amount = Column(Float, nullable=True, default=0.0)
    customer_approved = Column(String(20), nullable=False, default="pending")
    outbound_tracking = Column(String(80), nullable=True)
    status = Column(String(30), nullable=False, default="diagnosing", index=True)
    turnaround_days = Column(Integer, nullable=True)
    completed_date = Column(Date, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class WarrantyClaim(Base):
    __tablename__ = "warranty_claims"

    id = Column(Integer, primary_key=True, index=True)
    claim_number = Column(String(60), unique=True, nullable=False, index=True)
    rma_id = Column(Integer, ForeignKey("rmas.id", ondelete="SET NULL"), nullable=True, index=True)
    customer_account_id = Column(
        Integer, ForeignKey("customer_accounts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    part_number = Column(String(80), nullable=False, index=True)
    claim_amount = Column(Float, nullable=False, default=0.0)
    warranty_status = Column(String(30), nullable=False, default="pending", index=True)
    submitted_date = Column(Date, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class SparePart(Base):
    __tablename__ = "spare_parts"

    id = Column(Integer, primary_key=True, index=True)
    part_number = Column(String(80), unique=True, nullable=False, index=True)
    name = Column(String(200), nullable=False)
    compatible_projects = Column(String(255), nullable=True)
    stock_qty = Column(Integer, nullable=False, default=0)
    min_stock_qty = Column(Integer, nullable=False, default=5)
    lead_time_days = Column(Integer, nullable=False, default=14)
    unit_price = Column(Float, nullable=False, default=0.0)
    status = Column(String(30), nullable=False, default="available")
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class EOLNotice(Base):
    __tablename__ = "eol_notices"

    id = Column(Integer, primary_key=True, index=True)
    notice_number = Column(String(60), unique=True, nullable=False, index=True)
    part_number = Column(String(80), nullable=False, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="SET NULL"), nullable=True, index=True)
    title = Column(String(200), nullable=False)
    announcement_date = Column(Date, nullable=False)
    last_time_buy_date = Column(Date, nullable=True)
    end_of_support_date = Column(Date, nullable=True)
    replacement_part = Column(String(80), nullable=True)
    status = Column(String(30), nullable=False, default="active", index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
