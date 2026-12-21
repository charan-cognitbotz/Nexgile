from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies.auth import get_current_user, require_admin
from app.models.auth import User
from app.models.collaboration import IntegrationSyncLog
from app.models.production import ProductionRecord
from app.models.program import WorkOrder
from app.models.quality import NCR
from app.models.supply_chain import BOM, Inventory, PurchaseOrder

router = APIRouter(prefix="/integrations", tags=["Integrations"])

INTEGRATION_CATALOG = [
    {
        "system": "ERP",
        "adapter_mode": "mock_adapter",
        "connected": False,
        "entities": ["Orders", "Purchase Orders", "Invoices", "Customer Master", "Item Master"],
        "description": "Simulated ERP adapter (no live external ERP endpoint configured).",
    },
    {
        "system": "MES",
        "adapter_mode": "mock_adapter",
        "connected": False,
        "entities": ["Work Order Progress", "Machine Status", "Production Results", "Yield"],
        "description": "Simulated MES adapter reading local FactoryIQ production tables.",
    },
    {
        "system": "PLM",
        "adapter_mode": "mock_adapter",
        "connected": False,
        "entities": ["BOM", "ECO", "ECN", "Drawings", "Specifications"],
        "description": "Simulated PLM adapter reading local BOM & ECO tables.",
    },
    {
        "system": "QMS",
        "adapter_mode": "mock_adapter",
        "connected": False,
        "entities": ["NCR", "CAPA", "Audits", "Certifications", "Test Records"],
        "description": "Simulated QMS adapter reading local Quality tables.",
    },
    {
        "system": "WMS",
        "adapter_mode": "mock_adapter",
        "connected": False,
        "entities": ["Inventory", "Stock Movements", "Shipments", "Tracking Events"],
        "description": "Simulated WMS adapter reading local Inventory & Shipment tables.",
    },
]


@router.get("/status")
def get_integrations_status(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    logs = db.query(IntegrationSyncLog).order_by(IntegrationSyncLog.synced_at.desc()).limit(25).all()
    last_by_sys = {}
    for l in logs:
        if l.system_name not in last_by_sys:
            last_by_sys[l.system_name] = l.synced_at.isoformat()

    systems = []
    for item in INTEGRATION_CATALOG:
        systems.append({
            **item,
            "last_sync_at": last_by_sys.get(item["system"]),
        })

    return {
        "systems": systems,
        "sync_logs": [
            {
                "id": l.id,
                "system_name": l.system_name,
                "status": l.status,
                "records_synced": l.records_synced,
                "error_message": l.error_message,
                "synced_at": l.synced_at.isoformat(),
            }
            for l in logs
        ],
    }


@router.post("/sync/{system_name}")
def trigger_simulated_sync(
    system_name: str,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    sys_upper = system_name.upper()
    valid = {s["system"] for s in INTEGRATION_CATALOG}
    if sys_upper not in valid:
        raise HTTPException(status_code=404, detail="Unknown integration system.")

    count_map = {
        "ERP": db.query(PurchaseOrder).count(),
        "MES": db.query(WorkOrder).count() + db.query(ProductionRecord).count(),
        "PLM": db.query(BOM).count(),
        "QMS": db.query(NCR).count(),
        "WMS": db.query(Inventory).count(),
    }
    rec_count = count_map.get(sys_upper, 0)
    log = IntegrationSyncLog(
        system_name=sys_upper,
        status="simulated_ok",
        records_synced=rec_count,
        synced_at=datetime.now(timezone.utc),
    )
    db.add(log)
    db.commit()
    return {"system_name": sys_upper, "status": "simulated_ok", "records_synced": rec_count}
