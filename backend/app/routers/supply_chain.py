from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies.auth import require_permissions
from app.models.auth import User
from app.models.program import Site
from app.models.supply_chain import Forecast, Inventory, PurchaseOrder, Shipment, StockMovement, Supplier

router = APIRouter(prefix="/supply-chain", tags=["Supply Chain & Materials"])


class SupplierCreate(BaseModel):
    code: str
    name: str
    category: Optional[str] = None
    country: Optional[str] = None
    on_time_delivery_pct: float = 95.0
    quality_rating_pct: float = 98.0
    risk_level: str = "low"


class POCreate(BaseModel):
    po_number: str
    supplier_id: int
    project_id: Optional[int] = None
    order_date: date
    expected_delivery_date: Optional[date] = None
    total_amount: float = Field(..., ge=0)
    ordered_qty: int = Field(100, gt=0)


class POUpdate(BaseModel):
    status: Optional[str] = None
    received_qty: Optional[int] = None


class InventoryCreate(BaseModel):
    part_number: str
    part_name: str
    site_id: int
    supplier_id: Optional[int] = None
    quantity_on_hand: int = 0
    safety_stock: int = 10
    reorder_point: int = 20
    max_stock: int = 1000
    warehouse: str = "WH-MAIN"
    bin_location: str = "A-01"
    unit_cost: float = 0.0


class StockAdjustRequest(BaseModel):
    movement_type: str = Field(..., pattern="^(receipt|allocation|adjustment|issue)$")
    quantity: int
    reference: Optional[str] = None


class ShipmentCreate(BaseModel):
    tracking_number: str
    purchase_order_id: Optional[int] = None
    project_id: Optional[int] = None
    carrier: str
    origin: str
    destination: str
    eta_date: Optional[date] = None
    status: str = "in_transit"


class ShipmentUpdate(BaseModel):
    status: str
    delivered_date: Optional[date] = None


class ForecastCreate(BaseModel):
    project_id: int
    part_number: str
    period_month: str
    customer_forecast_qty: int
    committed_qty: int
    actual_qty: int = 0


@router.get("/suppliers")
def list_suppliers(
    current_user: User = Depends(require_permissions("supply_chain:read")),
    db: Session = Depends(get_db),
):
    return [
        {
            "id": s.id,
            "code": s.code,
            "name": s.name,
            "category": s.category,
            "country": s.country,
            "on_time_delivery_pct": s.on_time_delivery_pct,
            "quality_rating_pct": s.quality_rating_pct,
            "risk_level": s.risk_level,
            "status": s.status,
        }
        for s in db.query(Supplier).order_by(Supplier.name).all()
    ]


@router.post("/suppliers", status_code=status.HTTP_201_CREATED)
def create_supplier(
    payload: SupplierCreate,
    current_user: User = Depends(require_permissions("supply_chain:write")),
    db: Session = Depends(get_db),
):
    if db.query(Supplier).filter(Supplier.code == payload.code).first():
        raise HTTPException(status_code=409, detail="Supplier code already exists.")
    sup = Supplier(**payload.model_dump())
    db.add(sup)
    db.commit()
    db.refresh(sup)
    return {"id": sup.id, "code": sup.code}


@router.get("/purchase-orders")
def list_purchase_orders(
    current_user: User = Depends(require_permissions("supply_chain:read")),
    db: Session = Depends(get_db),
):
    suppliers = {s.id: s.name for s in db.query(Supplier).all()}
    return [
        {
            "id": po.id,
            "po_number": po.po_number,
            "supplier_id": po.supplier_id,
            "supplier_name": suppliers.get(po.supplier_id),
            "project_id": po.project_id,
            "order_date": po.order_date.isoformat(),
            "expected_delivery_date": po.expected_delivery_date.isoformat() if po.expected_delivery_date else None,
            "total_amount": po.total_amount,
            "ordered_qty": po.ordered_qty,
            "received_qty": po.received_qty,
            "pending_qty": max(0, po.ordered_qty - po.received_qty),
            "status": po.status,
        }
        for po in db.query(PurchaseOrder).order_by(PurchaseOrder.id.desc()).all()
    ]


@router.post("/purchase-orders", status_code=status.HTTP_201_CREATED)
def create_purchase_order(
    payload: POCreate,
    current_user: User = Depends(require_permissions("supply_chain:write")),
    db: Session = Depends(get_db),
):
    if db.query(PurchaseOrder).filter(PurchaseOrder.po_number == payload.po_number).first():
        raise HTTPException(status_code=409, detail="PO number already exists.")
    po = PurchaseOrder(**payload.model_dump())
    db.add(po)
    db.commit()
    db.refresh(po)
    return {"id": po.id, "po_number": po.po_number}


@router.patch("/purchase-orders/{po_id}")
def update_purchase_order(
    po_id: int,
    payload: POUpdate,
    current_user: User = Depends(require_permissions("supply_chain:write")),
    db: Session = Depends(get_db),
):
    po = db.query(PurchaseOrder).filter(PurchaseOrder.id == po_id).first()
    if not po:
        raise HTTPException(status_code=404, detail="PO not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(po, k, v)
    db.commit()
    return {"id": po.id, "status": po.status, "received_qty": po.received_qty}


@router.get("/inventory")
def list_inventory(
    current_user: User = Depends(require_permissions("supply_chain:read")),
    db: Session = Depends(get_db),
):
    sites = {s.id: s.name for s in db.query(Site).all()}
    return [
        {
            "id": i.id,
            "part_number": i.part_number,
            "part_name": i.part_name,
            "site_id": i.site_id,
            "site_name": sites.get(i.site_id),
            "quantity_on_hand": i.quantity_on_hand,
            "allocated_qty": i.allocated_qty,
            "available_qty": max(0, i.quantity_on_hand - i.allocated_qty),
            "safety_stock": i.safety_stock,
            "reorder_point": i.reorder_point,
            "max_stock": i.max_stock,
            "warehouse": i.warehouse,
            "bin_location": i.bin_location,
            "low_stock": i.quantity_on_hand <= i.reorder_point,
        }
        for i in db.query(Inventory).order_by(Inventory.part_number).all()
    ]


@router.post("/inventory", status_code=status.HTTP_201_CREATED)
def create_inventory(
    payload: InventoryCreate,
    current_user: User = Depends(require_permissions("supply_chain:write")),
    db: Session = Depends(get_db),
):
    inv = Inventory(**payload.model_dump())
    db.add(inv)
    db.commit()
    db.refresh(inv)
    return {"id": inv.id, "part_number": inv.part_number}


@router.post("/inventory/{inv_id}/adjust")
def adjust_inventory(
    inv_id: int,
    payload: StockAdjustRequest,
    current_user: User = Depends(require_permissions("supply_chain:write")),
    db: Session = Depends(get_db),
):
    inv = db.query(Inventory).filter(Inventory.id == inv_id).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Inventory item not found.")

    if payload.movement_type == "receipt":
        inv.quantity_on_hand += payload.quantity
    elif payload.movement_type == "allocation":
        inv.allocated_qty += payload.quantity
    elif payload.movement_type == "issue":
        inv.quantity_on_hand = max(0, inv.quantity_on_hand - payload.quantity)
    else:
        inv.quantity_on_hand = max(0, payload.quantity)

    db.add(StockMovement(
        inventory_id=inv.id,
        movement_type=payload.movement_type,
        quantity=payload.quantity,
        reference=payload.reference,
    ))
    db.commit()
    return {"id": inv.id, "quantity_on_hand": inv.quantity_on_hand, "allocated_qty": inv.allocated_qty}


@router.get("/shipments")
def list_shipments(
    current_user: User = Depends(require_permissions("supply_chain:read")),
    db: Session = Depends(get_db),
):
    return [
        {
            "id": s.id,
            "tracking_number": s.tracking_number,
            "carrier": s.carrier,
            "origin": s.origin,
            "destination": s.destination,
            "eta_date": s.eta_date.isoformat() if s.eta_date else None,
            "delivered_date": s.delivered_date.isoformat() if s.delivered_date else None,
            "status": s.status,
        }
        for s in db.query(Shipment).order_by(Shipment.id.desc()).all()
    ]


@router.post("/shipments", status_code=status.HTTP_201_CREATED)
def create_shipment(
    payload: ShipmentCreate,
    current_user: User = Depends(require_permissions("supply_chain:write")),
    db: Session = Depends(get_db),
):
    sh = Shipment(**payload.model_dump(), shipped_date=date.today())
    db.add(sh)
    db.commit()
    db.refresh(sh)
    return {"id": sh.id, "tracking_number": sh.tracking_number}


@router.patch("/shipments/{shipment_id}")
def update_shipment(
    shipment_id: int,
    payload: ShipmentUpdate,
    current_user: User = Depends(require_permissions("supply_chain:write")),
    db: Session = Depends(get_db),
):
    sh = db.query(Shipment).filter(Shipment.id == shipment_id).first()
    if not sh:
        raise HTTPException(status_code=404, detail="Shipment not found.")
    sh.status = payload.status
    if payload.delivered_date:
        sh.delivered_date = payload.delivered_date
    db.commit()
    return {"id": sh.id, "status": sh.status}


@router.get("/forecasts")
def list_forecasts(
    current_user: User = Depends(require_permissions("supply_chain:read")),
    db: Session = Depends(get_db),
):
    return [
        {
            "id": f.id,
            "project_id": f.project_id,
            "part_number": f.part_number,
            "period_month": f.period_month,
            "customer_forecast_qty": f.customer_forecast_qty,
            "committed_qty": f.committed_qty,
            "actual_qty": f.actual_qty,
            "deviation_pct": f.deviation_pct,
            "status": f.status,
        }
        for f in db.query(Forecast).order_by(Forecast.period_month.desc()).all()
    ]


@router.post("/forecasts", status_code=status.HTTP_201_CREATED)
def create_forecast(
    payload: ForecastCreate,
    current_user: User = Depends(require_permissions("supply_chain:write")),
    db: Session = Depends(get_db),
):
    dev = 0.0
    if payload.customer_forecast_qty > 0:
        dev = round(((payload.committed_qty - payload.customer_forecast_qty) / payload.customer_forecast_qty) * 100.0, 1)
    fc = Forecast(**payload.model_dump(), deviation_pct=dev)
    db.add(fc)
    db.commit()
    db.refresh(fc)
    return {"id": fc.id, "deviation_pct": fc.deviation_pct}
