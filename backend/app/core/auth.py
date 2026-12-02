from typing import Optional, List
from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.user import User
from app.models.role import Role
from app.core.security import decode_access_token
from app.core.errors import APIError


def get_token_from_header(authorization: Optional[str] = Header(None)) -> str:
    if not authorization:
        raise APIError(
            code="AUTHENTICATION_REQUIRED",
            message="Authorization header with Bearer token is required.",
            status_code=status.HTTP_401_UNAUTHORIZED
        )
    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise APIError(
            code="INVALID_AUTH_HEADER",
            message="Invalid Authorization header format. Expected 'Bearer <token>'.",
            status_code=status.HTTP_401_UNAUTHORIZED
        )
    return parts[1]


def get_current_user(
    token: str = Depends(get_token_from_header),
    db: Session = Depends(get_db)
) -> User:
    payload = decode_access_token(token)
    if not payload or "sub" not in payload:
        raise APIError(
            code="INVALID_OR_EXPIRED_TOKEN",
            message="Access token is invalid or has expired. Please log in again.",
            status_code=status.HTTP_401_UNAUTHORIZED
        )

    user_id = payload["sub"]
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise APIError(
            code="USER_NOT_FOUND",
            message="Authenticated user record does not exist.",
            status_code=status.HTTP_401_UNAUTHORIZED
        )
    if not user.is_active:
        raise APIError(
            code="ACCOUNT_INACTIVE",
            message="User account is deactivated. Contact an administrator.",
            status_code=status.HTTP_403_FORBIDDEN
        )
    return user


def get_optional_current_user(
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db)
) -> Optional[User]:
    if not authorization:
        return None
    try:
        parts = authorization.split()
        if len(parts) == 2 and parts[0].lower() == "bearer":
            payload = decode_access_token(parts[1])
            if payload and "sub" in payload:
                user = db.query(User).filter(User.id == payload["sub"], User.is_active == True).first()
                return user
    except Exception:
        pass
    return None


def require_roles(*allowed_roles: str):
    """
    Factory creating a dependency to enforce role-based authorization.
    Example: Depends(require_roles("ROLE_ADMIN", "ROLE_SUPERVISOR"))
    """
    def role_checker(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> User:
        user_role_name = None
        if user.role:
            user_role_name = user.role.name
        elif user.role_id:
            role = db.query(Role).filter(Role.id == user.role_id).first()
            if role:
                user_role_name = role.name

        if not user_role_name or user_role_name not in allowed_roles:
            raise APIError(
                code="INSUFFICIENT_PERMISSIONS",
                message=f"Access denied. Requires one of roles: {list(allowed_roles)}. Current role: '{user_role_name or 'None'}'.",
                status_code=status.HTTP_403_FORBIDDEN
            )
        return user

    return role_checker
