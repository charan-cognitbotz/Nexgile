from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class PermissionOut(BaseModel):
    id: int
    code: str
    module: str
    description: Optional[str] = None

    model_config = {"from_attributes": True}


class RoleOut(BaseModel):
    id: int
    name: str
    category: str
    description: Optional[str] = None

    model_config = {"from_attributes": True}


class ProjectAccessItem(BaseModel):
    project_id: int
    project_code: Optional[str] = None
    project_name: Optional[str] = None
    access_level: str = "viewer"


class SiteAccessItem(BaseModel):
    site_id: int
    site_code: Optional[str] = None
    site_name: Optional[str] = None
    access_level: str = "viewer"


class UserOut(BaseModel):
    id: int
    email: str
    full_name: str
    user_type: str
    department: Optional[str] = None
    is_active: bool
    role_id: int
    role_name: Optional[str] = None
    role_category: Optional[str] = None
    customer_account_id: Optional[int] = None
    theme_preference: str = "light"
    notification_preferences: Optional[Dict[str, Any]] = None
    permissions: List[str] = []
    assigned_projects: List[ProjectAccessItem] = []
    assigned_sites: List[SiteAccessItem] = []
    created_at: datetime

    model_config = {"from_attributes": True}


class LoginRequest(BaseModel):
    email: str
    password: str
    remember_me: bool = False


class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=150)
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=8)
    confirm_password: str
    account_category: str = Field(..., pattern="^(customer|internal)$")
    role_id: Optional[int] = None
    department: Optional[str] = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserOut


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=8)
    confirm_password: str


class ForgotPasswordRequest(BaseModel):
    email: str


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(..., min_length=8)
    confirm_password: str


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=150)
    department: Optional[str] = None
    theme_preference: Optional[str] = Field(None, pattern="^(light|dark)$")
    notification_preferences: Optional[Dict[str, Any]] = None


class UserCreateRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=150)
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=8)
    role_id: int
    user_type: str = Field("internal", pattern="^(customer|internal)$")
    department: Optional[str] = None
    customer_account_id: Optional[int] = None
    is_active: bool = True
    project_ids: List[int] = []
    site_ids: List[int] = []


class UserUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=150)
    role_id: Optional[int] = None
    user_type: Optional[str] = Field(None, pattern="^(customer|internal)$")
    department: Optional[str] = None
    customer_account_id: Optional[int] = None
    is_active: Optional[bool] = None
    project_ids: Optional[List[int]] = None
    site_ids: Optional[List[int]] = None


class UserStatusRequest(BaseModel):
    is_active: bool
