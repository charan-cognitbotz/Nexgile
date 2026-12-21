from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, Date, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import relationship
from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class ProductionLine(Base):
    __tablename__ = "production_lines"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(150), nullable=False)
    site_id = Column(Integer, ForeignKey("sites.id", ondelete="CASCADE"), nullable=False, index=True)
    capacity_per_hour = Column(Integer, nullable=False, default=100)
    status = Column(String(30), nullable=False, default="operational")
    is_active = Column(Boolean, default=True, nullable=False)

    site = relationship("Site", back_populates="production_lines")
    production_records = relationship("ProductionRecord", back_populates="production_line", cascade="all, delete-orphan")


class ProductionRecord(Base):
    __tablename__ = "production_records"

    id = Column(Integer, primary_key=True, index=True)
    work_order_id = Column(Integer, ForeignKey("work_orders.id", ondelete="CASCADE"), nullable=False, index=True)
    production_line_id = Column(
        Integer, ForeignKey("production_lines.id", ondelete="CASCADE"), nullable=False, index=True
    )
    record_date = Column(Date, nullable=False, index=True)
    shift = Column(String(20), nullable=False, default="A")  # A | B | C
    planned_qty = Column(Integer, nullable=False, default=0)
    actual_qty = Column(Integer, nullable=False, default=0)
    wip_qty = Column(Integer, nullable=False, default=0)
    good_qty = Column(Integer, nullable=False, default=0)
    rework_qty = Column(Integer, nullable=False, default=0)
    scrap_qty = Column(Integer, nullable=False, default=0)
    yield_pct = Column(Float, nullable=False, default=100.0)
    oee_pct = Column(Float, nullable=False, default=85.0)
    is_sample_data = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    work_order = relationship("WorkOrder", back_populates="production_records")
    production_line = relationship("ProductionLine", back_populates="production_records")


class InlineInspection(Base):
    __tablename__ = "inline_inspections"

    id = Column(Integer, primary_key=True, index=True)
    work_order_id = Column(Integer, ForeignKey("work_orders.id", ondelete="CASCADE"), nullable=False, index=True)
    production_line_id = Column(Integer, ForeignKey("production_lines.id", ondelete="CASCADE"), nullable=False, index=True)
    inspection_type = Column(String(30), nullable=False, default="AOI")  # AOI | X-ray | Visual
    station = Column(String(80), nullable=False)
    units_inspected = Column(Integer, nullable=False, default=0)
    defect_count = Column(Integer, nullable=False, default=0)
    defect_category = Column(String(100), nullable=True)
    defect_mode = Column(String(120), nullable=True)
    inspected_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
