from datetime import date, datetime, timedelta, timezone
from sqlalchemy.orm import Session

from app.models.after_sales import EOLNotice, RMA, RepairCase, SparePart, WarrantyClaim
from app.models.auth import Permission, Role, User, UserProjectAccess, UserSiteAccess
from app.models.collaboration import ActivityLog, Document, IntegrationSyncLog, KnowledgeArticle, Notification
from app.models.production import InlineInspection, ProductionLine, ProductionRecord
from app.models.program import CustomerAccount, Milestone, Program, Project, Site, WorkOrder
from app.models.quality import Audit, CAPA, CalibrationRecord, Certification, NCR, QualityIssue, SPCMeasurement
from app.models.supply_chain import BOM, ECO, Forecast, Inventory, PurchaseOrder, Shipment, Supplier
from app.utils.security import hash_password

PERMISSIONS = [
    ("dashboard:view", "dashboard", "View main and role-based dashboards"),
    ("projects:read", "projects", "View programs, projects, milestones, and work orders"),
    ("projects:write", "projects", "Create and edit projects and work orders"),
    ("production:read", "production", "View production lines, WIP, yield, and shift output"),
    ("production:write", "production", "Record and update production runs"),
    ("quality:read", "quality", "View quality issues, NCR, CAPA, audits, and certifications"),
    ("quality:write", "quality", "Create and manage quality issues, NCR, CAPA, and audits"),
    ("supply_chain:read", "supply_chain", "View suppliers, POs, inventory, and shipments"),
    ("supply_chain:write", "supply_chain", "Create and update POs, inventory, and shipments"),
    ("after_sales:read", "after_sales", "View RMAs, repair cases, warranty claims, and spare parts"),
    ("after_sales:write", "after_sales", "Create and manage RMAs and repair cases"),
    ("documents:read", "documents", "View and download documents and knowledge base"),
    ("documents:write", "documents", "Upload documents and manage approvals"),
    ("analytics:read", "analytics", "View executive and operational analytics and reports"),
    ("users:manage", "users", "Create, edit, activate/deactivate users, and assign roles"),
    ("settings:manage", "settings", "Manage system-wide settings and roles"),
]

ROLE_DEFINITIONS = {
    "Administrator": {
        "category": "internal",
        "description": "Full platform administration, user management, and system settings",
        "permissions": [p[0] for p in PERMISSIONS],
    },
    # Customer Roles
    "Customer - Engineering": {
        "category": "customer",
        "description": "Customer engineering team with project, quality, and document access",
        "permissions": ["dashboard:view", "projects:read", "quality:read", "documents:read", "documents:write"],
    },
    "Customer - Supply Chain / Procurement": {
        "category": "customer",
        "description": "Customer procurement with PO, shipment, and forecast visibility",
        "permissions": ["dashboard:view", "projects:read", "supply_chain:read", "supply_chain:write", "documents:read"],
    },
    "Customer - Quality / Compliance": {
        "category": "customer",
        "description": "Customer quality representative with NCR, CAPA, and audit visibility",
        "permissions": ["dashboard:view", "projects:read", "quality:read", "documents:read", "analytics:read"],
    },
    "Customer - Program / Project Management": {
        "category": "customer",
        "description": "Customer program manager overseeing milestones, production, and delivery",
        "permissions": ["dashboard:view", "projects:read", "production:read", "supply_chain:read", "quality:read", "documents:read", "analytics:read"],
    },
    "Customer - After-Sales / Service": {
        "category": "customer",
        "description": "Customer service team managing RMAs, repairs, and warranty claims",
        "permissions": ["dashboard:view", "after_sales:read", "after_sales:write", "documents:read"],
    },
    # Internal Roles
    "Internal - Customer Success / Account Team": {
        "category": "internal",
        "description": "Account team overseeing customer programs, delivery, and analytics",
        "permissions": [
            "dashboard:view", "projects:read", "projects:write", "production:read",
            "quality:read", "supply_chain:read", "after_sales:read", "documents:read",
            "documents:write", "analytics:read",
        ],
    },
    "Internal - Production Planning": {
        "category": "internal",
        "description": "Production planners managing work orders, schedules, and capacity",
        "permissions": ["dashboard:view", "projects:read", "projects:write", "production:read", "production:write", "supply_chain:read", "documents:read"],
    },
    "Internal - Manufacturing Operations": {
        "category": "internal",
        "description": "Shop-floor operations managing lines, WIP, yield, and shift output",
        "permissions": ["dashboard:view", "projects:read", "production:read", "production:write", "quality:read", "quality:write", "documents:read"],
    },
    "Internal - Quality Engineering": {
        "category": "internal",
        "description": "Quality engineers managing NCRs, CAPAs, SPC, audits, and certifications",
        "permissions": ["dashboard:view", "projects:read", "production:read", "quality:read", "quality:write", "documents:read", "documents:write", "analytics:read"],
    },
    "Internal - Logistics / Supply Chain": {
        "category": "internal",
        "description": "Supply chain specialists managing suppliers, POs, inventory, and shipments",
        "permissions": ["dashboard:view", "projects:read", "supply_chain:read", "supply_chain:write", "documents:read", "analytics:read"],
    },
    "Internal - Service / Repair": {
        "category": "internal",
        "description": "After-sales technicians managing RMAs, diagnostics, repairs, and spare parts",
        "permissions": ["dashboard:view", "after_sales:read", "after_sales:write", "quality:read", "documents:read"],
    },
}


def seed_database(db: Session) -> None:
    """Idempotently seed roles, permissions, demo users, and sample operational data.

    Safe to run on every startup:
    - Inserts any missing permissions, roles, or demo users without overwriting
      existing user passwords or resetting existing records.
    - Seeds sample operational data only when projects do not yet exist.
    """
    # 1. Ensure all permissions exist
    existing_perms = {p.code: p for p in db.query(Permission).all()}
    perm_map = dict(existing_perms)
    for code, module, desc in PERMISSIONS:
        if code not in perm_map:
            perm = Permission(code=code, module=module, description=desc)
            db.add(perm)
            perm_map[code] = perm
    db.flush()

    # 2. Ensure all roles exist and have their baseline permissions
    existing_roles = {r.name: r for r in db.query(Role).all()}
    role_map = dict(existing_roles)
    for role_name, cfg in ROLE_DEFINITIONS.items():
        if role_name not in role_map:
            role = Role(
                name=role_name,
                category=cfg["category"],
                description=cfg["description"],
            )
            role.permissions = [perm_map[c] for c in cfg["permissions"]]
            db.add(role)
            role_map[role_name] = role
    db.flush()

    # 3. Ensure sample sites & customer account exist
    site_tx = db.query(Site).filter(Site.code == "SITE-AUS-01").first()
    if not site_tx:
        site_tx = Site(
            name="Austin Precision Hub",
            code="SITE-AUS-01",
            country="USA",
            city="Austin",
            timezone="America/Chicago",
            site_type="manufacturing",
        )
        db.add(site_tx)

    site_de = db.query(Site).filter(Site.code == "SITE-STR-02").first()
    if not site_de:
        site_de = Site(
            name="Stuttgart Electronics Plant",
            code="SITE-STR-02",
            country="Germany",
            city="Stuttgart",
            timezone="Europe/Berlin",
            site_type="manufacturing",
        )
        db.add(site_de)

    acct_acme = db.query(CustomerAccount).filter(CustomerAccount.code == "CUST-ACME").first()
    if not acct_acme:
        acct_acme = CustomerAccount(
            name="Acme Industrial Systems",
            code="CUST-ACME",
            industry="Industrial Automation",
            tier="enterprise",
            status="active",
        )
        db.add(acct_acme)
    db.flush()

    # 4. Ensure all 7 demo users exist (never overwrite existing passwords)
    demo_users_spec = [
        ("admin@factoryiq.local", "Elena Vance", "Admin@1234", "Administrator", "internal", "Platform Administration", None),
        ("exec@factoryiq.local", "Marcus Chen", "Factory@1234", "Internal - Customer Success / Account Team", "internal", "Executive & Accounts", None),
        ("prod@factoryiq.local", "Priya Nair", "Factory@1234", "Internal - Manufacturing Operations", "internal", "Manufacturing Operations", None),
        ("quality@factoryiq.local", "David Miller", "Factory@1234", "Internal - Quality Engineering", "internal", "Quality Engineering", None),
        ("supply@factoryiq.local", "Sofia Alvarez", "Factory@1234", "Internal - Logistics / Supply Chain", "internal", "Supply Chain", None),
        ("service@factoryiq.local", "Liam O'Connor", "Factory@1234", "Internal - Service / Repair", "internal", "After-Sales Service", None),
        ("customer@acme.local", "Claire Bennett", "Customer@1234", "Customer - Program / Project Management", "customer", "Program Management", acct_acme.id),
    ]
    user_map = {}
    for email, name, pwd, role_name, utype, dept, cust_id in demo_users_spec:
        normalized_email = email.strip().lower()
        existing_user = db.query(User).filter(User.email == normalized_email).first()
        if existing_user:
            user_map[normalized_email] = existing_user
        else:
            u = User(
                email=normalized_email,
                full_name=name,
                hashed_password=hash_password(pwd),
                role_id=role_map[role_name].id,
                customer_account_id=cust_id,
                user_type=utype,
                department=dept,
                is_active=True,
            )
            db.add(u)
            user_map[normalized_email] = u
    db.flush()

    # 5. Seed sample operational data only if no programs exist yet
    if db.query(Program).count() > 0:
        db.commit()
        return

    acct_acme.account_manager_id = user_map["exec@factoryiq.local"].id

    # Sample Programs & Projects
    today = date.today()
    prog1 = Program(
        code="PRG-2026-01",
        name="NextGen Servo Drive Platform",
        customer_account_id=acct_acme.id,
        owner_id=user_map["exec@factoryiq.local"].id,
        status="active",
        health_status="green",
        start_date=today - timedelta(days=90),
        target_end_date=today + timedelta(days=180),
        description="High-efficiency industrial servo controller family (Sample Program)",
    )
    prog2 = Program(
        code="PRG-2026-02",
        name="Smart Vision Sensor Array",
        customer_account_id=acct_acme.id,
        owner_id=user_map["exec@factoryiq.local"].id,
        status="active",
        health_status="amber",
        start_date=today - timedelta(days=60),
        target_end_date=today + timedelta(days=140),
        description="Edge AI optical inspection module (Sample Program)",
    )
    db.add_all([prog1, prog2])
    db.flush()

    proj1 = Project(
        code="PRJ-SRV-101",
        name="Servo Controller Gen-4 EVT/DVT",
        program_id=prog1.id,
        site_id=site_tx.id,
        manager_id=user_map["exec@factoryiq.local"].id,
        npi_stage="dvt",
        status="active",
        health_status="green",
        progress_pct=72.0,
        start_date=today - timedelta(days=75),
        target_date=today + timedelta(days=45),
    )
    proj2 = Project(
        code="PRJ-VIS-202",
        name="Vision Module Optical Calibration",
        program_id=prog2.id,
        site_id=site_de.id,
        manager_id=user_map["prod@factoryiq.local"].id,
        npi_stage="pvt",
        status="at_risk",
        health_status="amber",
        progress_pct=54.0,
        start_date=today - timedelta(days=50),
        target_date=today + timedelta(days=30),
    )
    proj3 = Project(
        code="PRJ-PWR-303",
        name="48V Power Distribution Subassembly",
        program_id=prog1.id,
        site_id=site_tx.id,
        manager_id=user_map["prod@factoryiq.local"].id,
        npi_stage="mp",
        status="active",
        health_status="green",
        progress_pct=91.0,
        start_date=today - timedelta(days=120),
        target_date=today + timedelta(days=15),
    )
    db.add_all([proj1, proj2, proj3])
    db.flush()

    # Assign project & site access to customer user and operational leads
    db.add_all([
        UserProjectAccess(user_id=user_map["customer@acme.local"].id, project_id=proj1.id, access_level="viewer"),
        UserProjectAccess(user_id=user_map["customer@acme.local"].id, project_id=proj2.id, access_level="viewer"),
        UserSiteAccess(user_id=user_map["prod@factoryiq.local"].id, site_id=site_tx.id, access_level="manager"),
        UserSiteAccess(user_id=user_map["quality@factoryiq.local"].id, site_id=site_tx.id, access_level="operator"),
    ])

    db.add_all([
        Milestone(project_id=proj1.id, title="DVT Design Freeze", stage_gate="DVT", due_date=today + timedelta(days=10), status="in_progress", owner_id=user_map["exec@factoryiq.local"].id, sort_order=1),
        Milestone(project_id=proj2.id, title="PVT Pilot Run Sign-off", stage_gate="PVT", due_date=today - timedelta(days=2), status="delayed", owner_id=user_map["prod@factoryiq.local"].id, sort_order=1),
    ])

    # Production Lines & Work Orders
    line1 = ProductionLine(code="LINE-SMT-A", name="SMT Assembly Line A", site_id=site_tx.id, capacity_per_hour=120, status="operational")
    line2 = ProductionLine(code="LINE-FA-B", name="Final Assembly Line B", site_id=site_de.id, capacity_per_hour=80, status="operational")
    db.add_all([line1, line2])
    db.flush()

    wo1 = WorkOrder(
        wo_number="WO-2026-1001",
        project_id=proj1.id,
        site_id=site_tx.id,
        production_line_id=line1.id,
        part_number="ASM-SRV-400",
        quantity_planned=500,
        quantity_completed=420,
        status="in_progress",
        priority="high",
    )
    wo2 = WorkOrder(
        wo_number="WO-2026-1002",
        project_id=proj2.id,
        site_id=site_de.id,
        production_line_id=line2.id,
        part_number="ASM-VIS-210",
        quantity_planned=300,
        quantity_completed=240,
        status="in_progress",
        priority="normal",
    )
    db.add_all([wo1, wo2])
    db.flush()

    # Sample Production Records (6 days)
    for i in range(6):
        rec_day = today - timedelta(days=5 - i)
        db.add(ProductionRecord(
            work_order_id=wo1.id,
            production_line_id=line1.id,
            record_date=rec_day,
            shift="A",
            planned_qty=100,
            actual_qty=94 + (i % 5),
            wip_qty=18 - i,
            good_qty=91 + (i % 4),
            rework_qty=2,
            scrap_qty=1,
            yield_pct=round(95.5 + (i * 0.4), 1),
            oee_pct=round(84.0 + (i * 0.8), 1),
            is_sample_data=True,
        ))

    # Quality Issues, NCR, CAPA, Audit, Certification
    qi1 = QualityIssue(
        issue_code="QI-2026-011",
        project_id=proj2.id,
        site_id=site_de.id,
        title="Optical lens alignment drift on Shift B",
        severity="high",
        status="open",
        reported_by_id=user_map["quality@factoryiq.local"].id,
    )
    qi2 = QualityIssue(
        issue_code="QI-2026-012",
        project_id=proj1.id,
        site_id=site_tx.id,
        title="Solder paste volume variance on U14 pad",
        severity="medium",
        status="investigating",
        reported_by_id=user_map["prod@factoryiq.local"].id,
    )
    db.add_all([qi1, qi2])
    db.flush()

    ncr1 = NCR(
        ncr_number="NCR-2026-004",
        quality_issue_id=qi1.id,
        project_id=proj2.id,
        work_order_id=wo2.id,
        defect_type="Optical Misalignment",
        disposition="rework",
        status="open",
        root_cause_summary="Fixture pin wear after 12k cycles",
        owner_id=user_map["quality@factoryiq.local"].id,
    )
    db.add(ncr1)
    db.flush()

    db.add(CAPA(
        capa_number="CAPA-2026-002",
        ncr_id=ncr1.id,
        project_id=proj2.id,
        title="Replace hardened alignment pins & add SPC check",
        methodology="8d",
        status="in_progress",
        due_date=today + timedelta(days=12),
        owner_id=user_map["quality@factoryiq.local"].id,
    ))
    db.add(Audit(
        audit_code="AUD-ISO-2026-01",
        title="ISO 9001 Surveillance Audit - Austin",
        audit_type="iso",
        site_id=site_tx.id,
        auditor_name="TUV Rheinland",
        scheduled_date=today + timedelta(days=20),
        status="scheduled",
    ))
    db.add(Certification(
        cert_number="CERT-ISO9001-AUS",
        name="ISO 9001:2015 Quality Management",
        standard="ISO 9001",
        site_id=site_tx.id,
        issuing_body="TUV Rheinland",
        issue_date=today - timedelta(days=330),
        expiry_date=today + timedelta(days=25),
        status="expiring_soon",
    ))

    # Supply Chain
    sup1 = Supplier(
        code="SUP-INF-01",
        name="Infineon Semiconductor Supply",
        category="Electronics",
        country="Germany",
        on_time_delivery_pct=96.4,
        quality_rating_pct=99.1,
        risk_level="low",
        status="approved",
    )
    sup2 = Supplier(
        code="SUP-OPT-02",
        name="Kyoto Precision Optics",
        category="Optics",
        country="Japan",
        on_time_delivery_pct=88.5,
        quality_rating_pct=97.2,
        risk_level="medium",
        status="approved",
    )
    db.add_all([sup1, sup2])
    db.flush()

    po1 = PurchaseOrder(
        po_number="PO-2026-501",
        supplier_id=sup1.id,
        project_id=proj1.id,
        order_date=today - timedelta(days=10),
        expected_delivery_date=today + timedelta(days=5),
        total_amount=48500.0,
        status="pending_delivery",
    )
    po2 = PurchaseOrder(
        po_number="PO-2026-502",
        supplier_id=sup2.id,
        project_id=proj2.id,
        order_date=today - timedelta(days=4),
        expected_delivery_date=today + timedelta(days=14),
        total_amount=22300.0,
        status="issued",
    )
    db.add_all([po1, po2])
    db.flush()

    db.add_all([
        Inventory(part_number="IC-MCU-32F4", part_name="ARM Cortex-M4 MCU", site_id=site_tx.id, supplier_id=sup1.id, quantity_on_hand=140, safety_stock=200, reorder_point=250, unit_cost=6.4),
        Inventory(part_number="OPT-LENS-12MM", part_name="12mm Precision Glass Lens", site_id=site_de.id, supplier_id=sup2.id, quantity_on_hand=480, safety_stock=150, reorder_point=200, unit_cost=18.2),
    ])
    db.add_all([
        Shipment(tracking_number="SHP-DHL-88412", purchase_order_id=po1.id, project_id=proj1.id, carrier="DHL Express", origin="Munich, DE", destination="Austin, US", shipped_date=today - timedelta(days=2), eta_date=today + timedelta(days=2), status="in_transit"),
        Shipment(tracking_number="SHP-FDX-99201", purchase_order_id=po2.id, project_id=proj2.id, carrier="FedEx Freight", origin="Kyoto, JP", destination="Stuttgart, DE", shipped_date=today - timedelta(days=1), eta_date=today + timedelta(days=4), status="customs_hold"),
    ])

    # After-Sales
    rma1 = RMA(
        rma_number="RMA-2026-301",
        customer_account_id=acct_acme.id,
        project_id=proj1.id,
        part_number="ASM-SRV-400",
        serial_number="SN-400-8819",
        failure_reason="Intermittent over-current fault under 80% load",
        quantity=2,
        status="diagnosing",
        received_date=today - timedelta(days=3),
    )
    db.add(rma1)
    db.flush()
    db.add(RepairCase(
        case_number="REP-2026-109",
        rma_id=rma1.id,
        technician_id=user_map["service@factoryiq.local"].id,
        diagnosis="Gate driver IC thermal fatigue",
        status="in_repair",
        turnaround_days=4,
    ))

    # Documents & Approvals
    db.add(Document(
        doc_number="DOC-ENG-001",
        title="Servo Gen-4 DVT Schematic & BOM Pack",
        category="engineering",
        project_id=proj1.id,
        current_version=2,
        approval_status="in_review",
        uploaded_by_id=user_map["exec@factoryiq.local"].id,
    ))

    # Notifications for admin & key users
    now = datetime.now(timezone.utc)
    for u in user_map.values():
        db.add_all([
            Notification(
                user_id=u.id,
                title="Project Milestone Delayed",
                message="PRJ-VIS-202 PVT Pilot Run Sign-off is past due by 2 days.",
                category="project_delay",
                severity="warning",
                entity_type="project",
                entity_id=proj2.id,
                is_read=False,
                created_at=now - timedelta(hours=2),
            ),
            Notification(
                user_id=u.id,
                title="High Severity Quality Issue",
                message="QI-2026-011: Optical lens alignment drift reported at Stuttgart.",
                category="quality_issue",
                severity="critical",
                entity_type="quality_issue",
                entity_id=qi1.id,
                is_read=False,
                created_at=now - timedelta(hours=5),
            ),
            Notification(
                user_id=u.id,
                title="Certification Expiring Soon",
                message="ISO 9001:2015 (Austin) expires in 25 days.",
                category="certification_expiry",
                severity="warning",
                entity_type="certification",
                entity_id=1,
                is_read=True,
                created_at=now - timedelta(days=1),
            ),
        ])

    db.add(ActivityLog(
        user_id=user_map["admin@factoryiq.local"].id,
        action="system.seed",
        entity_type="system",
        details={"note": "Initial FactoryIQ roles, permissions, and sample data seeded"},
    ))
    db.commit()


def seed_extended_data(db: Session) -> None:
    """Idempotently seed Phase 5-12 extended tables without modifying existing records."""
    if db.query(SPCMeasurement).count() > 0:
        return

    today = date.today()
    proj = db.query(Project).first()
    site = db.query(Site).first()
    wo = db.query(WorkOrder).first()
    line = db.query(ProductionLine).first()
    acct = db.query(CustomerAccount).first()
    if not (proj and site and wo and line and acct):
        return

    # SPC Measurements (10 points for torque spec 4.8 - 5.2 Nm)
    for val in [5.01, 4.98, 5.04, 5.02, 4.95, 5.06, 5.00, 4.99, 5.03, 5.01]:
        db.add(SPCMeasurement(project_id=proj.id, parameter_name="Torque Spec (Nm)", measured_value=val, usl=5.20, lsl=4.80))

    # Calibration
    db.add(CalibrationRecord(
        equipment_code="EQ-TORQ-01",
        equipment_name="Digital Torque Analyzer #1",
        site_id=site.id,
        last_calibrated=today - timedelta(days=90),
        next_due=today + timedelta(days=275),
        gage_rr_pct=6.4,
        status="calibrated",
    ))

    # Inline Inspections
    db.add_all([
        InlineInspection(work_order_id=wo.id, production_line_id=line.id, inspection_type="AOI", station="AOI-01", units_inspected=400, defect_count=4, defect_category="Solder Bridge", defect_mode="Fine-pitch IC"),
        InlineInspection(work_order_id=wo.id, production_line_id=line.id, inspection_type="X-ray", station="XRAY-01", units_inspected=120, defect_count=2, defect_category="BGA Void", defect_mode="Void > 25%"),
    ])

    # BOM & ECO
    db.add(BOM(bom_code="BOM-SRV-400-A", project_id=proj.id, part_number="ASM-SRV-400", revision="A", component_part_number="IC-MCU-32F4", component_name="ARM Cortex-M4 MCU", quantity_per=1.0))
    db.add(ECO(eco_number="ECO-2026-019", project_id=proj.id, title="Upgrade gate resistor to 0603 pulse-rated", reason="Thermal margin", impact_level="low", status="approved"))

    # Forecast
    db.add(Forecast(project_id=proj.id, part_number="ASM-SRV-400", period_month=today.strftime("%Y-%m"), customer_forecast_qty=600, committed_qty=500, actual_qty=420, deviation_pct=-16.7, status="review_needed"))

    # After-sales extended
    db.add(WarrantyClaim(claim_number="WC-2026-008", customer_account_id=acct.id, part_number="ASM-SRV-400", claim_amount=1450.0, warranty_status="pending", submitted_date=today - timedelta(days=2)))
    db.add(SparePart(part_number="SP-FAN-48V", name="48V High-Static Cooling Fan", compatible_projects="PRJ-SRV-101, PRJ-PWR-303", stock_qty=42, min_stock_qty=10, lead_time_days=7, unit_price=34.5))
    db.add(EOLNotice(notice_number="EOL-2026-003", part_number="IC-LEGACY-12", project_id=proj.id, title="Legacy Optocoupler End-of-Life Notice", announcement_date=today - timedelta(days=15), last_time_buy_date=today + timedelta(days=90), end_of_support_date=today + timedelta(days=365), replacement_part="IC-OPTO-24", status="active"))

    # Knowledge Base
    db.add_all([
        KnowledgeArticle(title="SMT Reflow Profile Standard (Lead-Free)", category="process", content="Peak temperature 245C +/- 5C, time above liquidus 60-90 seconds.", tags="SMT,Reflow,IPC"),
        KnowledgeArticle(title="PPAP Level 3 Submission Checklist", category="test_procedure", content="Includes Design Records, PFMEA, Control Plan, MSA, Dimensional Results, and PSW.", tags="PPAP,Quality"),
        KnowledgeArticle(title="Customer Portal SLA & Escalation Matrix", category="sla", content="Critical quality issues acknowledged within 2 hours; RMA intake within 24 hours.", tags="SLA,Support"),
    ])

    # Simulated Integration Sync Logs
    db.add(IntegrationSyncLog(system_name="ERP", status="simulated_ok", records_synced=2))
    db.add(IntegrationSyncLog(system_name="MES", status="simulated_ok", records_synced=6))

    db.commit()
