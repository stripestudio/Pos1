from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decode_token
from app.models.tenant import User, UserRole

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


class CurrentUser:
    """Lightweight auth context attached to every protected request."""

    def __init__(self, user: User):
        self.id: UUID = user.id
        self.business_id: UUID = user.business_id
        self.branch_id: UUID | None = user.branch_id
        self.role: UserRole = user.role
        self.name: str = user.name


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> CurrentUser:
    payload = decode_token(token)
    if not payload or payload.get("type") != "access":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")

    user = db.get(User, UUID(payload["sub"]))
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found or inactive")

    # Second line of defense: scope this DB session to the caller's tenant so
    # Postgres row-level security enforces isolation even if a query forgets
    # a business_id filter. Belt-and-braces alongside the app-layer filtering.
    db.execute(text("SET LOCAL app.current_business_id = :bid"), {"bid": str(user.business_id)})

    return CurrentUser(user)


def require_roles(*roles: UserRole):
    """Usage: Depends(require_roles(UserRole.owner, UserRole.manager))"""

    def checker(current_user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if current_user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{current_user.role.value}' is not permitted to perform this action",
            )
        return current_user

    return checker
