from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import select
from uuid import UUID

from app.core.database import get_db
from app.core.security import hash_password, verify_password, create_access_token, create_refresh_token, decode_token
from app.models.tenant import Business, User, UserRole, AuditLog
from app.schemas.tenant import BusinessCreate, BusinessOut, LoginRequest, TokenResponse, RefreshRequest

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/signup", response_model=BusinessOut, status_code=status.HTTP_201_CREATED)
def signup(payload: BusinessCreate, db: Session = Depends(get_db)):
    """Creates a new business (tenant) with its owner account. This is the only
    endpoint that creates a Business without an authenticated user."""
    existing = db.scalar(select(User).where(User.phone == payload.owner_phone))
    if existing:
        raise HTTPException(status_code=400, detail="A user with this phone number already exists")

    business = Business(name=payload.business_name)
    db.add(business)
    db.flush()  # get business.id before creating the owner

    owner = User(
        business_id=business.id,
        name=payload.owner_name,
        phone=payload.owner_phone,
        email=payload.owner_email,
        password_hash=hash_password(payload.owner_password),
        role=UserRole.owner,
    )
    db.add(owner)
    db.add(AuditLog(business_id=business.id, user_id=owner.id, action="business.created", entity="business", entity_id=str(business.id)))
    db.commit()
    db.refresh(business)
    return business


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.phone == payload.phone))
    if not user or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid phone number or password")

    access = create_access_token(user.id, user.business_id, user.role.value)
    refresh = create_refresh_token(user.id)
    return TokenResponse(access_token=access, refresh_token=refresh)


@router.post("/refresh", response_model=TokenResponse)
def refresh_token(payload: RefreshRequest, db: Session = Depends(get_db)):
    data = decode_token(payload.refresh_token)
    if not data or data.get("type") != "refresh":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired refresh token")

    user = db.get(User, UUID(data["sub"]))
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found or inactive")

    access = create_access_token(user.id, user.business_id, user.role.value)
    new_refresh = create_refresh_token(user.id)
    return TokenResponse(access_token=access, refresh_token=new_refresh)
