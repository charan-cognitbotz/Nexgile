from datetime import datetime, timezone
from sqlalchemy import Column, Date, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class Supplier(Base):
    __tablename__ = "suppliers"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(150), nullable=False, index=True)
    category = Column(String(80), nullable=True)
    country = Column(String(80), nullable=True)
    on_time_delivery_pct = Column(Float, nullable=False, default=95.0)
    quality_rating_pct = Column(Float, nullable=False, default=98.0)
    risk_level = Column(String(20), nullable=False, default="low")
    status = Column(String(30), nullable=False, default="approved")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class PurchaseOrder(Base):
    __tablename__ = "purchase_orders"

    id = Column(Integer, primary_key=True, index=True)
    po_number = Column(String(60), unique=True, nullable=False, index=True)
    supplier_id = Column(Integer, ForeignKey("suppliers.id", ondelete="RESTRICT"), nullable=False, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="SET NULL"), nullable=True, index=True)
    order_date = Column(Date, nullable=False)
    expected_delivery_date = Column(Date, nullable=True)
    total_amount = Column(Float, nullable=False, default=0.0)
    received_qty = Column(Integer, nullable=False, default=0)
    ordered_qty = Column(Integer, nullable=False, default=100)
    currency = Column(String(10), nullable=False, default="USD")
    status = Column(String(30), nullable=False, default="issued", index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Inventory(Base):
    __tablename__ = "inventory"
    __table_args__ = (UniqueConstraint("part_number", "site_id", name="uq_inventory_part_site"),)

    id = Column(Integer, primary_key=True, index=True)
    part_number = Column(String(80), nullable=False, index=True)
    part_name = Column(String(200), nullable=False)
    site_id = Column(Integer, ForeignKey("sites.id", ondelete="CASCADE"), nullable=False, index=True)
    supplier_id = Column(Integer, ForeignKey("suppliers.id", ondelete="SET NULL"), nullable=True, index=True)
    quantity_on_hand = Column(Integer, nullable=False, default=0)
    allocated_qty = Column(Integer, nullable=False, default=0)
    safety_stock = Column(Integer, nullable=False, default=10)
    reorder_point = Column(Integer, nullable=False, default=20)
    max_stock = Column(Integer, nullable=False, default=1000)
    warehouse = Column(String(80), nullable=True, default="WH-MAIN")
    bin_location = Column(String(60), nullable=True, default="A-01")
    unit_of_measure = Column(String(20), nullable=False, default="pcs")
    unit_cost = Column(Float, nullable=False, default=0.0)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class StockMovement(Base):
    __tablename__ = "stock_movements"

    id = Column(Integer, primary_key=True, index=True)
    inventory_id = Column(Integer, ForeignKey("inventory.id", ondelete="CASCADE"), nullable=False, index=True)
    movement_type = Column(String(30), nullable=False)  # receipt | allocation | adjustment | issue
    quantity = Column(Integer, nullable=False)
    reference = Column(String(120), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Shipment(Base):
    __tablename__ = "shipments"

    id = Column(Integer, primary_key=True, index=True)
    tracking_number = Column(String(80), unique=True, nullable=False, index=True)
    purchase_order_id = Column(
        Integer, ForeignKey("purchase_orders.id", ondelete="SET NULL"), nullable=True, index=True
    )
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="SET NULL"), nullable=True, index=True)
    carrier = Column(String(80), nullable=False)
    origin = Column(String(120), nullable=False)
    destination = Column(String(120), nullable=False)
    shipped_date = Column(Date, nullable=True)
    eta_date = Column(Date, nullable=True)
    delivered_date = Column(Date, nullable=True)
    status = Column(String(30), nullable=False, default="in_transit", index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Forecast(Base):
    __tablename__ = "forecasts"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    part_number = Column(String(80), nullable=False, index=True)
    period_month = Column(String(7), nullable=False, index=True)  # YYYY-MM
    customer_forecast_qty = Column(Integer, nullable=False, default=0)
    committed_qty = Column(Integer, nullable=False, default=0)
    actual_qty = Column(Integer, nullable=False, default=0)
    deviation_pct = Column(Float, nullable=False, default=0.0)
    status = Column(String(30), nullable=False, default="submitted")
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class BOM(Base):
    __tablename__ = "boms"

    id = Column(Integer, primary_key=True, index=True)
    bom_code = Column(String(60), unique=True, nullable=False, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    part_number = Column(String(80), nullable=False, index=True)
    revision = Column(String(20), nullable=False, default="A")
    parent_part_number = Column(String(80), nullable=True)
    component_part_number = Column(String(80), nullable=False, index=True)
    component_name = Column(String(200), nullable=False)
    quantity_per = Column(Float, nullable=False, default=1.0)
    unit_of_measure = Column(String(20), nullable=False, default="pcs")
    status = Column(String(30), nullable=False, default="active")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class ECO(Base):
    __tablename__ = "ecos"

    id = Column(Integer, primary_key=True, index=True)
    eco_number = Column(String(60), unique=True, nullable=False, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    reason = Column(String(150), nullable=True)
    impact_level = Column(String(20), nullable=False, default="medium")
    status = Column(String(30), nullable=False, default="pending_review", index=True)
    requested_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    approved_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    effective_date = Column(Date, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
