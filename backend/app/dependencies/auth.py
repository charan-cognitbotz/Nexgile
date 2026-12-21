from typing import Callable, Iterable, Set
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models.auth import Role, User, UserProjectAccess, UserSiteAccess
from app.utils.security import decode_access_token

bearer_scheme = HTTPBearer(auto_error=False)


def get_user_permission_codes(user: User) -> Set[str]:
    """Collect all permission codes assigned to the user's role."""
    if not user.role or not user.role.permissions:
        return set()
    return {perm.code for perm in user.role.permissions}


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Validate Bearer JWT and return the active User with role & permissions."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials were not provided.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        payload = decode_access_token(credentials.credentials)
        user_id = int(payload.get("sub"))
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Access token has expired.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except (jwt.InvalidTokenError, TypeError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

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
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not found.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated. Contact an administrator.",
        )
    return user


def require_permissions(*required_codes: str) -> Callable:
    """Dependency enforcing that the authenticated user has all required permission codes."""

    def _checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role and current_user.role.name == "Administrator":
            return current_user
        user_perms = get_user_permission_codes(current_user)
        missing = [code for code in required_codes if code not in user_perms]
        if missing:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Missing required permissions: {', '.join(missing)}",
            )
        return current_user

    return _checker


def require_any_permission(codes: Iterable[str]) -> Callable:
    """Dependency enforcing that the authenticated user has at least one of the listed permissions."""
    code_list = list(codes)

    def _checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role and current_user.role.name == "Administrator":
            return current_user
        user_perms = get_user_permission_codes(current_user)
        if not any(code in user_perms for code in code_list):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions for this resource.",
            )
        return current_user

    return _checker


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """Dependency restricting access to Administrator role."""
    if not current_user.role or current_user.role.name != "Administrator":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator privileges required.",
        )
    return current_user


def check_project_access(
    db: Session, user: User, project_id: int, min_level: str = "viewer"
) -> bool:
    """Check whether user has project-level access (Admins and unrestricted internal roles pass)."""
    if user.role and user.role.name == "Administrator":
        return True
    if user.user_type == "internal" and not user.project_access:
        return True
    levels = {"viewer": 1, "contributor": 2, "manager": 3}
    access = (
        db.query(UserProjectAccess)
        .filter(UserProjectAccess.user_id == user.id, UserProjectAccess.project_id == project_id)
        .first()
    )
    if not access:
        return False
    return levels.get(access.access_level, 0) >= levels.get(min_level, 1)


def check_site_access(
    db: Session, user: User, site_id: int, min_level: str = "viewer"
) -> bool:
    """Check whether user has site-level access."""
    if user.role and user.role.name == "Administrator":
        return True
    if user.user_type == "internal" and not user.site_access:
        return True
    levels = {"viewer": 1, "operator": 2, "manager": 3}
    access = (
        db.query(UserSiteAccess)
        .filter(UserSiteAccess.user_id == user.id, UserSiteAccess.site_id == site_id)
        .first()
    )
    if not access:
        return False
    return levels.get(access.access_level, 0) >= levels.get(min_level, 1)
