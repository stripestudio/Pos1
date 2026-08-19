from uuid import UUID
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field

from app.models.tenant import UserRole


# ---------- Auth ----------
class LoginRequest(BaseModel):
    phone: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str


# ---------- Business (signup creates the first owner) ----------
class BusinessCreate(BaseModel):
    business_name: str = Field(min_length=2, max_length=150)
    owner_name: str
    owner_phone: str
    owner_password: str = Field(min_length=8)
    owner_email: EmailStr | None = None


class BusinessOut(BaseModel):
    id: UUID
    name: str
    logo_url: str | None
    primary_color: str
    subscription_plan: str
    created_at: datetime

    class Config:
        from_attributes = True


class BusinessBranding(BaseModel):
    name: str | None = None
    logo_url: str | None = None
    primary_color: str | None = None
    kra_pin: str | None = None


# ---------- Branch ----------
class BranchCreate(BaseModel):
    name: str
    address: str | None = None


class BranchOut(BaseModel):
    id: UUID
    name: str
    address: str | None
    is_active: bool

    class Config:
        from_attributes = True


# ---------- User ----------
class UserCreate(BaseModel):
    name: str
    phone: str
    email: EmailStr | None = None
    password: str = Field(min_length=8)
    role: UserRole
    branch_id: UUID | None = None


class UserOut(BaseModel):
    id: UUID
    name: str
    phone: str
    email: str | None
    role: UserRole
    branch_id: UUID | None
    is_active: bool

    class Config:
        from_attributes = True


class UserUpdate(BaseModel):
    name: str | None = None
    role: UserRole | None = None
    branch_id: UUID | None = None
    is_active: bool | None = None
