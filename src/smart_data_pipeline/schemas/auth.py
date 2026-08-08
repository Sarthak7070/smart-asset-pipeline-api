# src/app/schemas/auth.py
from datetime import datetime
from pydantic import BaseModel, EmailStr
from smart_data_pipeline.models.pipeline import UserRole
from typing import Optional

# Request Schema: Register
class UserCreate(BaseModel):
    email: EmailStr
    password: str
    role: UserRole = UserRole.DATA_ENGINEER


# Response Schema: User Read
class UserResponse(BaseModel):
    id: int
    email: EmailStr
    role: UserRole
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


# Response Schema: JWT Token
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# Schema for Decoded Token Payload
class TokenData(BaseModel):
    user_id: Optional[int] = None
    role: Optional[UserRole] = None