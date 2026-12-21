from datetime import datetime, timedelta, timezone
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.config import get_settings
from app.database import get_db
from app.dependencies.auth import get_current_user, get_user_permission_codes
from app.models.auth import PasswordResetToken, Role, User
from app.models.collaboration import ActivityLog
from app.models.program import Project, Site
from app.schemas.auth import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    LoginRequest,
    ProfileUpdateRequest,
    ProjectAccessItem,
    RegisterRequest,
    ResetPasswordRequest,
    RoleOut,
    SiteAccessItem,
    TokenResponse,
    UserOut,
)
from app.utils.security import (
    create_access_token,
    generate_reset_token,
    hash_password,
    hash_reset_token,
    validate_password_strength,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])
settings = get_settings()


def serialize_user(db: Session, user: User) -> UserOut:
    """Build a complete UserOut payload with role, permissions, projects, and sites."""
    projects_map = {p.id: p for p in db.query(Project).all()} if user.project_access else {}
    sites_map = {s.id: s for s in db.query(Site).all()} if user.site_access else {}

    assigned_projects = [
        ProjectAccessItem(
            project_id=pa.project_id,
            project_code=projects_map[pa.project_id].code if pa.project_id in projects_map else None,
            project_name=projects_map[pa.project_id].name if pa.project_id in projects_map else None,
            access_level=pa.access_level,
        )
        for pa in (user.project_access or [])
    ]
    assigned_sites = [
        SiteAccessItem(
            site_id=sa.site_id,
            site_code=sites_map[sa.site_id].code if sa.site_id in sites_map else None,
            site_name=sites_map[sa.site_id].name if sa.site_id in sites_map else None,
            access_level=sa.access_level,
        )
        for sa in (user.site_access or [])
    ]

    return UserOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        user_type=user.user_type,
        department=user.department,
        is_active=user.is_active,
        role_id=user.role_id,
        role_name=user.role.name if user.role else None,
        role_category=user.role.category if user.role else None,
        customer_account_id=user.customer_account_id,
        theme_preference=user.theme_preference or "light",
        notification_preferences=user.notification_preferences or {
            "project_delays": True,
            "quality_issues": True,
            "approvals": True,
            "shipments": True,
        },
        permissions=sorted(get_user_permission_codes(user)),
        assigned_projects=assigned_projects,
        assigned_sites=assigned_sites,
        created_at=user.created_at,
    )


@router.get("/roles", response_model=List[RoleOut])
def list_registration_roles(db: Session = Depends(get_db)):
    """Return non-administrator roles available for self-registration."""
    return (
        db.query(Role)
        .filter(Role.name != "Administrator")
        .order_by(Role.category, Role.name)
        .all()
    )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    if payload.password != payload.confirm_password:
        raise HTTPException(status_code=400, detail="Passwords do not match.")

    pwd_err = validate_password_strength(payload.password)
    if pwd_err:
        raise HTTPException(status_code=400, detail=pwd_err)

    email = payload.email.strip().lower()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    # Prevent self-assignment of Administrator privileges
    role = None
    if payload.role_id is not None:
        role = db.query(Role).filter(Role.id == payload.role_id).first()
        if not role:
            raise HTTPException(status_code=404, detail="Selected role not found.")
        if role.name == "Administrator":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot self-assign Administrator privileges.",
            )
        if role.category != payload.account_category:
            raise HTTPException(
                status_code=400,
                detail="Selected role does not match the chosen account category.",
            )
    else:
        default_role_name = (
            "Customer - Engineering"
            if payload.account_category == "customer"
            else "Internal - Manufacturing Operations"
        )
        role = db.query(Role).filter(Role.name == default_role_name).first()
        if not role:
            raise HTTPException(status_code=500, detail="Default role not configured.")

    user = User(
        email=email,
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        role_id=role.id,
        user_type=payload.account_category,
        department=payload.department,
        is_active=True,
    )
    db.add(user)
    db.flush()
    db.add(ActivityLog(user_id=user.id, action="auth.register", entity_type="user", entity_id=user.id))
    db.commit()

    user = (
        db.query(User)
        .options(joinedload(User.role).joinedload(Role.permissions))
        .filter(User.id == user.id)
        .first()
    )
    token = create_access_token(user.id, extra_claims={"role": user.role.name})
    return TokenResponse(
        access_token=token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=serialize_user(db, user),
    )


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = (
        db.query(User)
        .options(
            joinedload(User.role).joinedload(Role.permissions),
            joinedload(User.project_access),
            joinedload(User.site_access),
        )
        .filter(User.email == email)
        .first()
    )

    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is inactive. Please contact an administrator.",
        )

    ttl = timedelta(days=7) if payload.remember_me else timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    token = create_access_token(
        user.id,
        extra_claims={"role": user.role.name if user.role else ""},
        expires_delta=ttl,
    )

    db.add(ActivityLog(user_id=user.id, action="auth.login", entity_type="user", entity_id=user.id))
    db.commit()

    return TokenResponse(
        access_token=token,
        expires_in=int(ttl.total_seconds()),
        user=serialize_user(db, user),
    )


@router.post("/logout")
def logout(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.add(ActivityLog(user_id=current_user.id, action="auth.logout", entity_type="user", entity_id=current_user.id))
    db.commit()
    return {"message": "Logged out successfully."}


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return serialize_user(db, current_user)


@router.put("/me", response_model=UserOut)
def update_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
    if payload.department is not None:
        current_user.department = payload.department.strip() or None
    if payload.theme_preference is not None:
        current_user.theme_preference = payload.theme_preference
    if payload.notification_preferences is not None:
        current_user.notification_preferences = payload.notification_preferences

    db.add(ActivityLog(user_id=current_user.id, action="user.profile_update", entity_type="user", entity_id=current_user.id))
    db.commit()
    db.refresh(current_user)
    return serialize_user(db, current_user)


@router.post("/change-password")
def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.current_password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="Current password is incorrect.")
    if payload.new_password != payload.confirm_password:
        raise HTTPException(status_code=400, detail="New passwords do not match.")
    pwd_err = validate_password_strength(payload.new_password)
    if pwd_err:
        raise HTTPException(status_code=400, detail=pwd_err)

    current_user.hashed_password = hash_password(payload.new_password)
    db.add(ActivityLog(user_id=current_user.id, action="auth.change_password", entity_type="user", entity_id=current_user.id))
    db.commit()
    return {"message": "Password updated successfully."}


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    """Generate a secure password reset token (SMTP delivery is not configured)."""
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    response = {
        "message": "If an active account matches that email, a reset token has been generated.",
        "smtp_configured": False,
    }

    if user and user.is_active:
        raw_token, token_hash = generate_reset_token()
        reset_entry = PasswordResetToken(
            user_id=user.id,
            token_hash=token_hash,
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=30),
        )
        db.add(reset_entry)
        db.add(ActivityLog(user_id=user.id, action="auth.forgot_password", entity_type="user", entity_id=user.id))
        db.commit()
        if settings.DEBUG:
            response["dev_reset_token"] = raw_token

    return response


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    if payload.new_password != payload.confirm_password:
        raise HTTPException(status_code=400, detail="Passwords do not match.")
    pwd_err = validate_password_strength(payload.new_password)
    if pwd_err:
        raise HTTPException(status_code=400, detail=pwd_err)

    token_hash = hash_reset_token(payload.token.strip())
    entry = (
        db.query(PasswordResetToken)
        .filter(PasswordResetToken.token_hash == token_hash)
        .first()
    )
    if not entry or entry.used_at is not None:
        raise HTTPException(status_code=400, detail="Invalid or already used reset token.")

    now = datetime.now(timezone.utc)
    expires_at = entry.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < now:
        raise HTTPException(status_code=400, detail="Reset token has expired.")

    user = db.query(User).filter(User.id == entry.user_id).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=400, detail="User account is unavailable.")

    user.hashed_password = hash_password(payload.new_password)
    entry.used_at = now
    db.add(ActivityLog(user_id=user.id, action="auth.reset_password", entity_type="user", entity_id=user.id))
    db.commit()
    return {"message": "Password has been reset successfully."}
