from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict, field_validator
from app.schemas.auth import UserResponse
from app.core.security import validate_password_strength


class UserCreateRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=8, max_length=128, description="Minimum 8 characters, with letters and numbers")
    full_name: str = Field(..., min_length=2, max_length=100)
    role_name: str = Field(default="ROLE_ANALYST", description="ROLE_ANALYST, ROLE_SUPERVISOR, ROLE_ADMIN, ROLE_COMPLIANCE")

    @field_validator("password")
    @classmethod
    def validate_password_complexity(cls, v: str) -> str:
        if not validate_password_strength(v):
            raise ValueError("Password must be at least 8 characters long and contain at least one letter and one number.")
        return v


class UserUpdateRequest(BaseModel):
    full_name: Optional[str] = None
    role_name: Optional[str] = None
    is_active: Optional[bool] = None


class UserAdminResponse(BaseModel):
    user: UserResponse
    message: str
