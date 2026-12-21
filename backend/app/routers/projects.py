from datetime import date
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies.auth import check_project_access, get_current_user, require_permissions
from app.models.auth import User, UserProjectAccess
from app.models.collaboration import ActivityLog
from app.models.production import ProductionLine
from app.models.program import CustomerAccount, Milestone, Program, Project, Site, WorkOrder
from app.models.supply_chain import BOM, ECO

router = APIRouter(prefix="/projects", tags=["Programs & Projects"])


class ProgramCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=50)
    name: str = Field(..., min_length=2, max_length=200)
    customer_account_id: int
    health_status: str = "green"
    start_date: Optional[date] = None
    target_end_date: Optional[date] = None
    description: Optional[str] = None


class ProjectCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=50)
    name: str = Field(..., min_length=2, max_length=200)
    program_id: int
    site_id: int
    manager_id: Optional[int] = None
    npi_stage: str = "concept"
    priority: str = "normal"
    health_status: str = "green"
    status: str = "active"
    progress_pct: float = 0.0
    description: Optional[str] = None
    start_date: Optional[date] = None
    target_date: Optional[date] = None


class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    site_id: Optional[int] = None
    manager_id: Optional[int] = None
    npi_stage: Optional[str] = None
    priority: Optional[str] = None
    health_status: Optional[str] = None
    status: Optional[str] = None
    progress_pct: Optional[float] = None
    description: Optional[str] = None
    target_date: Optional[date] = None
    actual_completion_date: Optional[date] = None


class MilestoneCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    stage_gate: Optional[str] = None
    due_date: date
    depends_on_id: Optional[int] = None
    owner_id: Optional[int] = None


class MilestoneUpdate(BaseModel):
    status: Optional[str] = None
    approval_status: Optional[str] = None
    progress_pct: Optional[float] = None
    completed_date: Optional[date] = None


class WorkOrderCreate(BaseModel):
    wo_number: str = Field(..., min_length=2, max_length=60)
    project_id: int
    site_id: int
    production_line_id: Optional[int] = None
    part_number: str
    quantity_planned: int = Field(..., gt=0)
    priority: str = "normal"


class WorkOrderUpdate(BaseModel):
    status: Optional[str] = None
    quantity_completed: Optional[int] = None
    production_line_id: Optional[int] = None


class BOMCreate(BaseModel):
    bom_code: str
    project_id: int
    part_number: str
    revision: str = "A"
    component_part_number: str
    component_name: str
    quantity_per: float = 1.0
    unit_of_measure: str = "pcs"


class ECOCreate(BaseModel):
    eco_number: str
    project_id: int
    title: str
    description: Optional[str] = None
    reason: Optional[str] = None
    impact_level: str = "medium"


class ECOUpdate(BaseModel):
    status: str


def _visible_project_ids(db: Session, user: User) -> Optional[List[int]]:
    if user.role and user.role.name == "Administrator":
        return None
    if user.user_type == "internal" and not user.project_access:
        return None
    return [pa.project_id for pa in (user.project_access or [])]


@router.get("/meta/options")
def get_project_options(
    current_user: User = Depends(require_permissions("projects:read")),
    db: Session = Depends(get_db),
):
    return {
        "programs": [{"id": p.id, "code": p.code, "name": p.name} for p in db.query(Program).all()],
        "sites": [{"id": s.id, "code": s.code, "name": s.name} for s in db.query(Site).all()],
        "customers": [{"id": c.id, "code": c.code, "name": c.name} for c in db.query(CustomerAccount).all()],
        "users": [{"id": u.id, "full_name": u.full_name, "email": u.email} for u in db.query(User).filter(User.is_active.is_(True)).all()],
        "lines": [{"id": l.id, "code": l.code, "name": l.name, "site_id": l.site_id} for l in db.query(ProductionLine).all()],
    }


@router.get("/portfolio")
def get_portfolio_summary(
    current_user: User = Depends(require_permissions("projects:read")),
    db: Session = Depends(get_db),
):
    vis_ids = _visible_project_ids(db, current_user)
    q = db.query(Project).filter(Project.is_archived.is_(False))
    if vis_ids is not None:
        q = q.filter(Project.id.in_(vis_ids))
    projects = q.all()
    programs_count = db.query(Program).count()
    return {
        "total_programs": programs_count,
        "total_projects": len(projects),
        "active_projects": sum(1 for p in projects if p.status == "active"),
        "completed_projects": sum(1 for p in projects if p.status == "completed"),
        "delayed_projects": sum(1 for p in projects if p.status == "delayed"),
        "at_risk_projects": sum(1 for p in projects if p.status == "at_risk" or p.health_status in ("amber", "red")),
    }


@router.get("/programs")
def list_programs(
    current_user: User = Depends(require_permissions("projects:read")),
    db: Session = Depends(get_db),
):
    programs = db.query(Program).order_by(Program.id.desc()).all()
    customers = {c.id: c.name for c in db.query(CustomerAccount).all()}
    return [
        {
            "id": p.id,
            "code": p.code,
            "name": p.name,
            "customer_account_id": p.customer_account_id,
            "customer_name": customers.get(p.customer_account_id),
            "status": p.status,
            "health_status": p.health_status,
            "start_date": p.start_date.isoformat() if p.start_date else None,
            "target_end_date": p.target_end_date.isoformat() if p.target_end_date else None,
            "description": p.description,
        }
        for p in programs
    ]


@router.post("/programs", status_code=status.HTTP_201_CREATED)
def create_program(
    payload: ProgramCreate,
    current_user: User = Depends(require_permissions("projects:write")),
    db: Session = Depends(get_db),
):
    if db.query(Program).filter(Program.code == payload.code).first():
        raise HTTPException(status_code=409, detail="Program code already exists.")
    prog = Program(
        code=payload.code,
        name=payload.name,
        customer_account_id=payload.customer_account_id,
        owner_id=current_user.id,
        health_status=payload.health_status,
        start_date=payload.start_date,
        target_end_date=payload.target_end_date,
        description=payload.description,
    )
    db.add(prog)
    db.commit()
    db.refresh(prog)
    return {"id": prog.id, "code": prog.code, "name": prog.name}


@router.get("")
def list_projects(
    include_archived: bool = Query(False),
    status_filter: Optional[str] = Query(None),
    current_user: User = Depends(require_permissions("projects:read")),
    db: Session = Depends(get_db),
):
    vis_ids = _visible_project_ids(db, current_user)
    q = db.query(Project)
    if not include_archived:
        q = q.filter(Project.is_archived.is_(False))
    if vis_ids is not None:
        q = q.filter(Project.id.in_(vis_ids))
    if status_filter:
        q = q.filter(Project.status == status_filter)

    projects = q.order_by(Project.id.desc()).all()
    sites = {s.id: s.name for s in db.query(Site).all()}
    programs = {p.id: p.name for p in db.query(Program).all()}
    users = {u.id: u.full_name for u in db.query(User).all()}

    return [
        {
            "id": p.id,
            "code": p.code,
            "name": p.name,
            "program_id": p.program_id,
            "program_name": programs.get(p.program_id),
            "site_id": p.site_id,
            "site_name": sites.get(p.site_id),
            "manager_id": p.manager_id,
            "manager_name": users.get(p.manager_id),
            "npi_stage": p.npi_stage,
            "priority": p.priority,
            "status": p.status,
            "health_status": p.health_status,
            "progress_pct": p.progress_pct,
            "description": p.description,
            "start_date": p.start_date.isoformat() if p.start_date else None,
            "target_date": p.target_date.isoformat() if p.target_date else None,
            "actual_completion_date": p.actual_completion_date.isoformat() if p.actual_completion_date else None,
            "is_archived": p.is_archived,
        }
        for p in projects
    ]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreate,
    current_user: User = Depends(require_permissions("projects:write")),
    db: Session = Depends(get_db),
):
    if db.query(Project).filter(Project.code == payload.code).first():
        raise HTTPException(status_code=409, detail="Project code already exists.")
    proj = Project(
        code=payload.code,
        name=payload.name,
        program_id=payload.program_id,
        site_id=payload.site_id,
        manager_id=payload.manager_id or current_user.id,
        npi_stage=payload.npi_stage,
        priority=payload.priority,
        health_status=payload.health_status,
        status=payload.status,
        progress_pct=payload.progress_pct,
        description=payload.description,
        start_date=payload.start_date,
        target_date=payload.target_date,
    )
    db.add(proj)
    db.flush()
    db.add(ActivityLog(user_id=current_user.id, action="project.create", entity_type="project", entity_id=proj.id))
    db.commit()
    db.refresh(proj)
    return {"id": proj.id, "code": proj.code, "name": proj.name}


@router.put("/{project_id}")
def update_project(
    project_id: int,
    payload: ProjectUpdate,
    current_user: User = Depends(require_permissions("projects:write")),
    db: Session = Depends(get_db),
):
    if not check_project_access(db, current_user, project_id, "contributor"):
        raise HTTPException(status_code=403, detail="No write access to this project.")
    proj = db.query(Project).filter(Project.id == project_id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found.")

    for field, val in payload.model_dump(exclude_unset=True).items():
        setattr(proj, field, val)
    db.add(ActivityLog(user_id=current_user.id, action="project.update", entity_type="project", entity_id=proj.id))
    db.commit()
    return {"id": proj.id, "status": proj.status, "progress_pct": proj.progress_pct}


@router.patch("/{project_id}/archive")
def archive_project(
    project_id: int,
    current_user: User = Depends(require_permissions("projects:write")),
    db: Session = Depends(get_db),
):
    proj = db.query(Project).filter(Project.id == project_id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found.")
    proj.is_archived = not proj.is_archived
    db.commit()
    return {"id": proj.id, "is_archived": proj.is_archived}


@router.post("/{project_id}/team")
def assign_project_team(
    project_id: int,
    user_ids: List[int],
    current_user: User = Depends(require_permissions("projects:write")),
    db: Session = Depends(get_db),
):
    if not db.query(Project).filter(Project.id == project_id).first():
        raise HTTPException(status_code=404, detail="Project not found.")
    db.query(UserProjectAccess).filter(UserProjectAccess.project_id == project_id).delete()
    for uid in set(user_ids):
        db.add(UserProjectAccess(user_id=uid, project_id=project_id, access_level="contributor"))
    db.commit()
    return {"project_id": project_id, "assigned_count": len(set(user_ids))}


# Milestones & Gantt
@router.get("/{project_id}/milestones")
def list_milestones(
    project_id: int,
    current_user: User = Depends(require_permissions("projects:read")),
    db: Session = Depends(get_db),
):
    if not check_project_access(db, current_user, project_id):
        raise HTTPException(status_code=403, detail="Not authorized for this project.")
    today = date.today()
    ms = db.query(Milestone).filter(Milestone.project_id == project_id).order_by(Milestone.due_date.asc()).all()
    return [
        {
            "id": m.id,
            "project_id": m.project_id,
            "title": m.title,
            "stage_gate": m.stage_gate,
            "due_date": m.due_date.isoformat(),
            "completed_date": m.completed_date.isoformat() if m.completed_date else None,
            "status": m.status,
            "approval_status": m.approval_status,
            "progress_pct": m.progress_pct,
            "depends_on_id": m.depends_on_id,
            "is_overdue": m.status != "completed" and m.due_date < today,
        }
        for m in ms
    ]


@router.post("/{project_id}/milestones", status_code=status.HTTP_201_CREATED)
def create_milestone(
    project_id: int,
    payload: MilestoneCreate,
    current_user: User = Depends(require_permissions("projects:write")),
    db: Session = Depends(get_db),
):
    m = Milestone(
        project_id=project_id,
        title=payload.title,
        stage_gate=payload.stage_gate,
        due_date=payload.due_date,
        depends_on_id=payload.depends_on_id,
        owner_id=payload.owner_id or current_user.id,
    )
    db.add(m)
    db.commit()
    db.refresh(m)
    return {"id": m.id, "title": m.title}


@router.patch("/milestones/{milestone_id}")
def update_milestone(
    milestone_id: int,
    payload: MilestoneUpdate,
    current_user: User = Depends(require_permissions("projects:write")),
    db: Session = Depends(get_db),
):
    m = db.query(Milestone).filter(Milestone.id == milestone_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="Milestone not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(m, k, v)
    db.commit()
    return {"id": m.id, "status": m.status, "approval_status": m.approval_status}


# Work Orders
@router.get("/work-orders/list")
def list_work_orders(
    project_id: Optional[int] = Query(None),
    current_user: User = Depends(require_permissions("projects:read")),
    db: Session = Depends(get_db),
):
    q = db.query(WorkOrder)
    if project_id:
        q = q.filter(WorkOrder.project_id == project_id)
    vis_ids = _visible_project_ids(db, current_user)
    if vis_ids is not None:
        q = q.filter(WorkOrder.project_id.in_(vis_ids))
    lines = {l.id: l.name for l in db.query(ProductionLine).all()}
    return [
        {
            "id": w.id,
            "wo_number": w.wo_number,
            "project_id": w.project_id,
            "site_id": w.site_id,
            "production_line_id": w.production_line_id,
            "line_name": lines.get(w.production_line_id),
            "part_number": w.part_number,
            "quantity_planned": w.quantity_planned,
            "quantity_completed": w.quantity_completed,
            "status": w.status,
            "priority": w.priority,
        }
        for w in q.order_by(WorkOrder.id.desc()).all()
    ]


@router.post("/work-orders", status_code=status.HTTP_201_CREATED)
def create_work_order(
    payload: WorkOrderCreate,
    current_user: User = Depends(require_permissions("projects:write")),
    db: Session = Depends(get_db),
):
    if db.query(WorkOrder).filter(WorkOrder.wo_number == payload.wo_number).first():
        raise HTTPException(status_code=409, detail="Work order number already exists.")
    wo = WorkOrder(**payload.model_dump())
    db.add(wo)
    db.commit()
    db.refresh(wo)
    return {"id": wo.id, "wo_number": wo.wo_number}


@router.patch("/work-orders/{wo_id}")
def update_work_order(
    wo_id: int,
    payload: WorkOrderUpdate,
    current_user: User = Depends(require_permissions("projects:write")),
    db: Session = Depends(get_db),
):
    wo = db.query(WorkOrder).filter(WorkOrder.id == wo_id).first()
    if not wo:
        raise HTTPException(status_code=404, detail="Work order not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(wo, k, v)
    db.commit()
    return {"id": wo.id, "status": wo.status, "quantity_completed": wo.quantity_completed}


# BOM & ECO
@router.get("/engineering/boms")
def list_boms(
    project_id: Optional[int] = Query(None),
    current_user: User = Depends(require_permissions("projects:read")),
    db: Session = Depends(get_db),
):
    q = db.query(BOM)
    if project_id:
        q = q.filter(BOM.project_id == project_id)
    return [
        {
            "id": b.id,
            "bom_code": b.bom_code,
            "project_id": b.project_id,
            "part_number": b.part_number,
            "revision": b.revision,
            "component_part_number": b.component_part_number,
            "component_name": b.component_name,
            "quantity_per": b.quantity_per,
            "unit_of_measure": b.unit_of_measure,
            "status": b.status,
        }
        for b in q.order_by(BOM.id.desc()).all()
    ]


@router.post("/engineering/boms", status_code=status.HTTP_201_CREATED)
def create_bom(
    payload: BOMCreate,
    current_user: User = Depends(require_permissions("projects:write")),
    db: Session = Depends(get_db),
):
    bom = BOM(**payload.model_dump())
    db.add(bom)
    db.commit()
    db.refresh(bom)
    return {"id": bom.id, "bom_code": bom.bom_code}


@router.get("/engineering/ecos")
def list_ecos(
    project_id: Optional[int] = Query(None),
    current_user: User = Depends(require_permissions("projects:read")),
    db: Session = Depends(get_db),
):
    q = db.query(ECO)
    if project_id:
        q = q.filter(ECO.project_id == project_id)
    return [
        {
            "id": e.id,
            "eco_number": e.eco_number,
            "project_id": e.project_id,
            "title": e.title,
            "reason": e.reason,
            "impact_level": e.impact_level,
            "status": e.status,
            "created_at": e.created_at.isoformat(),
        }
        for e in q.order_by(ECO.id.desc()).all()
    ]


@router.post("/engineering/ecos", status_code=status.HTTP_201_CREATED)
def create_eco(
    payload: ECOCreate,
    current_user: User = Depends(require_permissions("projects:write")),
    db: Session = Depends(get_db),
):
    eco = ECO(**payload.model_dump(), requested_by_id=current_user.id)
    db.add(eco)
    db.commit()
    db.refresh(eco)
    return {"id": eco.id, "eco_number": eco.eco_number}


@router.patch("/engineering/ecos/{eco_id}")
def update_eco(
    eco_id: int,
    payload: ECOUpdate,
    current_user: User = Depends(require_permissions("projects:write")),
    db: Session = Depends(get_db),
):
    eco = db.query(ECO).filter(ECO.id == eco_id).first()
    if not eco:
        raise HTTPException(status_code=404, detail="ECO not found.")
    eco.status = payload.status
    if payload.status == "approved":
        eco.approved_by_id = current_user.id
    db.commit()
    return {"id": eco.id, "status": eco.status}
