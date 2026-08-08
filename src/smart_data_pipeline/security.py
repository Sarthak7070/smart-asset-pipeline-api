# src/app/security.py
from datetime import datetime, timedelta, timezone
from typing import Optional, Any
import bcrypt
from jose import jwt
from smart_data_pipeline.config import settings


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify plain text password against stored hash with 72-byte safe encoding."""
    # Convert string to UTF-8 bytes and truncate to 72 bytes to avoid bcrypt limit errors
    password_bytes = plain_password.encode('utf-8')[:72]
    hashed_bytes = hashed_password.encode('utf-8')

    return bcrypt.checkpw(password_bytes, hashed_bytes)


def get_password_hash(password: str) -> str:
    """Generate bcrypt password hash with safe 72-byte truncation."""
    # Convert string to UTF-8 bytes and truncate to 72 bytes
    password_bytes = password.encode('utf-8')[:72]

    # Generate salt and hash password
    salt = bcrypt.gensalt()
    hashed_bytes = bcrypt.hashpw(password_bytes, salt)

    return hashed_bytes.decode('utf-8')


def create_access_token(subject: str | Any, role: str, expires_delta: Optional[timedelta] = None) -> str:
    """Create signed JWT access token encoding user ID and assigned Role."""
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode = {
        "exp": expire,
        "sub": str(subject),  # User ID
        "role": role  # User Role (admin / data_engineer)
    }
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt