# src/smart_data_pipeline/dependencies.py
from typing import List
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from smart_data_pipeline.config import settings
from smart_data_pipeline.database import get_db
from smart_data_pipeline.models.pipeline import UserTable, UserRole
from smart_data_pipeline.schemas.auth import TokenData

# OAuth2 Scheme directing clients to token endpoint
oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_STR}/auth/token")


async def get_current_user(
        token: str = Depends(oauth2_scheme),
        db: AsyncSession = Depends(get_db)
) -> UserTable:
    """Validate incoming JWT token and fetch current authenticated User from database."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        user_id_str: str = payload.get("sub")
        role_str: str = payload.get("role")

        if user_id_str is None:
            raise credentials_exception

        token_data = TokenData(user_id=int(user_id_str), role=UserRole(role_str))
    except (JWTError, ValueError):
        raise credentials_exception

    # Query User from Database
    query = select(UserTable).where(UserTable.id == token_data.user_id)
    result = await db.execute(query)
    user = result.scalar_one_or_none()

    if user is None or not user.is_active:
        raise credentials_exception

    return user


class RoleChecker:
    """Dependency for Role-Based Access Control (RBAC)."""

    def __init__(self, allowed_roles: List[UserRole]):
        self.allowed_roles = allowed_roles

    def __call__(self, current_user: UserTable = Depends(get_current_user)) -> UserTable:
        if current_user.role not in self.allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Operation not permitted for your current user role."
            )
        return current_user