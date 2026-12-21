from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.dependencies.auth import get_current_user, require_admin
from app.models.auth import Role, User, UserProjectAccess, UserSiteAccess
from app.models.collaboration import ActivityLog
from app.models.program import CustomerAccount, Project, Site
from app.routers.auth import serialize_user
from app.schemas.auth import (
    RoleOut,
    UserCreateRequest,
    UserOut,
    UserStatusRequest,
    UserUpdateRequest,
)
from app.utils.security import hash_password, validate_password_strength

router = APIRouter(prefix="/users", tags=["User Management"])


@router.get("/meta/options")
def get_user_management_options(
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Return roles, projects, sites, and customer accounts for user forms."""
    roles = db.query(Role).order_by(Role.category, Role.name).all()
    projects = db.query(Project).order_by(Project.code).all()
    sites = db.query(Site).order_by(Site.code).all()
    customers = db.query(CustomerAccount).order_by(CustomerAccount.name).all()
    return {
        "roles": [RoleOut.model_validate(r) for r in roles],
        "projects": [{"id": p.id, "code": p.code, "name": p.name} for p in projects],
        "sites": [{"id": s.id, "code": s.code, "name": s.name} for s in sites],
        "customer_accounts": [{"id": c.id, "code": c.code, "name": c.name} for c in customers],
    }


@router.get("", response_model=List[UserOut])
def list_users(
    search: Optional[str] = Query(None),
    role_id: Optional[int] = Query(None),
    user_type: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None),
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    query = db.query(User).options(
        joinedload(User.role).joinedload(Role.permissions),
        joinedload(User.project_access),
        joinedload(User.site_access),
    )
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(User.full_name.ilike(term), User.email.ilike(term), User.department.ilike(term))
        )
    if role_id is not None:
        query = query.filter(User.role_id == role_id)
    if user_type:
        query = query.filter(User.user_type == user_type)
    if is_active is not None:
        query = query.filter(User.is_active == is_active)

    users = query.order_by(User.id.desc()).all()
    return [serialize_user(db, u) for u in users]


@router.get("/{user_id}", response_model=UserOut)
def get_user(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    is_admin = current_user.role and current_user.role.name == "Administrator"
    if not is_admin and current_user.id != user_id:
        raise HTTPException(status_code=403, detail="Not authorized to view this user.")

    user = (
        db.query(User)
        .options(
            joinedload(User.role).joinedload(Role.permissions),
            joinedload(User.project_access),
            joinedload(User.site_access),
        )
        .filter(User.id == user_id)
        .first()
    )
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    return serialize_user(db, user)


@router.post("", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreateRequest,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    email = payload.email.strip().lower()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="Email already registered.")

    pwd_err = validate_password_strength(payload.password)
    if pwd_err:
        raise HTTPException(status_code=400, detail=pwd_err)

    role = db.query(Role).filter(Role.id == payload.role_id).first()
    if not role:
        raise HTTPException(status_code=404, detail="Role not found.")

    user = User(
        email=email,
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        role_id=role.id,
        user_type=payload.user_type,
        department=payload.department,
        customer_account_id=payload.customer_account_id,
        is_active=payload.is_active,
    )
    db.add(user)
    db.flush()

    for pid in set(payload.project_ids):
        if db.query(Project.id).filter(Project.id == pid).first():
            db.add(UserProjectAccess(user_id=user.id, project_id=pid, access_level="contributor"))

    for sid in set(payload.site_ids):
        if db.query(Site.id).filter(Site.id == sid).first():
            db.add(UserSiteAccess(user_id=user.id, site_id=sid, access_level="operator"))

    db.add(ActivityLog(
        user_id=admin_user.id,
        action="user.create",
        entity_type="user",
        entity_id=user.id,
        details={"email": email, "role": role.name},
    ))
    db.commit()

    return get_user(user.id, admin_user, db)


@router.put("/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    payload: UserUpdateRequest,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.role_id is not None:
        role = db.query(Role).filter(Role.id == payload.role_id).first()
        if not role:
            raise HTTPException(status_code=404, detail="Role not found.")
        user.role_id = role.id
    if payload.user_type is not None:
        user.user_type = payload.user_type
    if payload.department is not None:
        user.department = payload.department
    if payload.customer_account_id is not None:
        user.customer_account_id = payload.customer_account_id
    if payload.is_active is not None:
        if user.id == admin_user.id and not payload.is_active:
            raise HTTPException(status_code=400, detail="Cannot deactivate your own account.")
        user.is_active = payload.is_active

    if payload.project_ids is not None:
        db.query(UserProjectAccess).filter(UserProjectAccess.user_id == user.id).delete()
        for pid in set(payload.project_ids):
            if db.query(Project.id).filter(Project.id == pid).first():
                db.add(UserProjectAccess(user_id=user.id, project_id=pid, access_level="contributor"))

    if payload.site_ids is not None:
        db.query(UserSiteAccess).filter(UserSiteAccess.user_id == user.id).delete()
        for sid in set(payload.site_ids):
            if db.query(Site.id).filter(Site.id == sid).first():
                db.add(UserSiteAccess(user_id=user.id, site_id=sid, access_level="operator"))

    db.add(ActivityLog(
        user_id=admin_user.id,
        action="user.update",
        entity_type="user",
        entity_id=user.id,
    ))
    db.commit()
    return get_user(user.id, admin_user, db)


@router.patch("/{user_id}/status", response_model=UserOut)
def update_user_status(
    user_id: int,
    payload: UserStatusRequest,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    if user.id == admin_user.id and not payload.is_active:
        raise HTTPException(status_code=400, detail="Cannot deactivate your own account.")

    user.is_active = payload.is_active
    db.add(ActivityLog(
        user_id=admin_user.id,
        action="user.status_change",
        entity_type="user",
        entity_id=user.id,
        details={"is_active": payload.is_active},
    ))
    db.commit()
    return get_user(user.id, admin_user, db)


@router.delete("/{user_id}")
def delete_user(
    user_id: int,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    if user_id == admin_user.id:
        raise HTTPException(status_code=400, detail="Cannot delete your own account.")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    db.delete(user)
    db.add(ActivityLog(
        user_id=admin_user.id,
        action="user.delete",
        entity_type="user",
        entity_id=user_id,
    ))
    db.commit()
    return {"message": "User deleted."}


@router.get("/{user_id}/activity")
def get_user_activity(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    is_admin = current_user.role and current_user.role.name == "Administrator"
    if not is_admin and current_user.id != user_id:
        raise HTTPException(status_code=403, detail="Not authorized to view this activity.")

    logs = (
        db.query(ActivityLog)
        .filter(ActivityLog.user_id == user_id)
        .order_by(ActivityLog.created_at.desc())
        .limit(25)
        .all()
    )
    return [
        {
            "id": l.id,
            "action": l.action,
            "entity_type": l.entity_type,
            "entity_id": l.entity_id,
            "details": l.details,
            "created_at": l.created_at,
        }
        for l in logs
    ]
