from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import select
from uuid import UUID

from app.core.database import get_db
from app.core.deps import get_current_user, require_roles, CurrentUser
from app.core.security import hash_password
from app.models.tenant import User, Branch, UserRole, AuditLog
from app.schemas.tenant import UserCreate, UserOut, UserUpdate, BranchCreate, BranchOut

router = APIRouter(tags=["users & branches"])


# ---------------- Branches ----------------
@router.post("/branches", response_model=BranchOut, status_code=status.HTTP_201_CREATED)
def create_branch(
    payload: BranchCreate,
    db: Session = Depends(get_db),
    current: CurrentUser = Depends(require_roles(UserRole.owner, UserRole.manager)),
):
    branch = Branch(business_id=current.business_id, name=payload.name, address=payload.address)
    db.add(branch)
    db.add(AuditLog(business_id=current.business_id, user_id=current.id, action="branch.created", entity="branch"))
    db.commit()
    db.refresh(branch)
    return branch


@router.get("/branches", response_model=list[BranchOut])
def list_branches(db: Session = Depends(get_db), current: CurrentUser = Depends(get_current_user)):
    # Tenant isolation: always filter by the caller's business_id, never trust a client-supplied id
    return db.scalars(select(Branch).where(Branch.business_id == current.business_id)).all()


# ---------------- Staff users ----------------
@router.post("/users", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_staff_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    current: CurrentUser = Depends(require_roles(UserRole.owner, UserRole.manager)),
):
    if payload.role == UserRole.owner and current.role != UserRole.owner:
        raise HTTPException(status_code=403, detail="Only an owner can create another owner account")

    existing = db.scalar(select(User).where(User.phone == payload.phone))
    if existing:
        raise HTTPException(status_code=400, detail="A user with this phone number already exists")

    if payload.branch_id:
        branch = db.get(Branch, payload.branch_id)
        if not branch or branch.business_id != current.business_id:
            raise HTTPException(status_code=404, detail="Branch not found")

    user = User(
        business_id=current.business_id,
        branch_id=payload.branch_id,
        name=payload.name,
        phone=payload.phone,
        email=payload.email,
        password_hash=hash_password(payload.password),
        role=payload.role,
    )
    db.add(user)
    db.add(AuditLog(
        business_id=current.business_id, user_id=current.id, action="user.created",
        entity="user", meta={"role": payload.role.value},
    ))
    db.commit()
    db.refresh(user)
    return user


@router.get("/users", response_model=list[UserOut])
def list_staff_users(
    db: Session = Depends(get_db),
    current: CurrentUser = Depends(require_roles(UserRole.owner, UserRole.manager)),
):
    return db.scalars(select(User).where(User.business_id == current.business_id)).all()


@router.patch("/users/{user_id}", response_model=UserOut)
def update_staff_user(
    user_id: UUID,
    payload: UserUpdate,
    db: Session = Depends(get_db),
    current: CurrentUser = Depends(require_roles(UserRole.owner, UserRole.manager)),
):
    user = db.get(User, user_id)
    if not user or user.business_id != current.business_id:
        raise HTTPException(status_code=404, detail="User not found")

    if payload.role == UserRole.owner and current.role != UserRole.owner:
        raise HTTPException(status_code=403, detail="Only an owner can promote a user to owner")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(user, field, value)

    db.add(AuditLog(business_id=current.business_id, user_id=current.id, action="user.updated", entity="user", entity_id=str(user_id)))
    db.commit()
    db.refresh(user)
    return user


@router.get("/users/me", response_model=UserOut)
def get_me(db: Session = Depends(get_db), current: CurrentUser = Depends(get_current_user)):
    user = db.get(User, current.id)
    return user
