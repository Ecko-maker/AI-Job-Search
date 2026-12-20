# backend/middleware/auth.py
# ─────────────────────────────────────────────────────────────
# JWT authentication for FastAPI.
# Verifies tokens issued by Auth.js (NextAuth v5) on the
# Next.js frontend, or tokens we issue ourselves.
# ─────────────────────────────────────────────────────────────

from __future__ import annotations
from datetime import datetime, timedelta
from typing import Optional
import uuid

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from config import settings
from database import get_db

# ── Password hashing ──────────────────────────────────────────
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# ── Bearer token extractor ────────────────────────────────────
bearer_scheme = HTTPBearer(auto_error=False)


# ── Token schemas ─────────────────────────────────────────────
class TokenData(BaseModel):
    user_id:  str
    email:    str
    tier:     str = "free"


class TokenResponse(BaseModel):
    access_token:  str
    token_type:    str = "bearer"
    expires_in:    int


# ── Token creation ────────────────────────────────────────────
def create_access_token(
    user_id: str,
    email: str,
    tier: str = "free",
    expires_delta: Optional[timedelta] = None,
) -> str:
    expire = datetime.utcnow() + (
        expires_delta or timedelta(minutes=settings.JWT_EXPIRE_MINS)
    )
    payload = {
        "sub":     user_id,
        "email":   email,
        "tier":    tier,
        "exp":     expire,
        "iat":     datetime.utcnow(),
        "jti":     str(uuid.uuid4()),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str) -> TokenData:
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
        return TokenData(
            user_id=payload["sub"],
            email=payload["email"],
            tier=payload.get("tier", "free"),
        )
    except JWTError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid token: {str(e)}",
            headers={"WWW-Authenticate": "Bearer"},
        ) from e


# ── Password helpers ──────────────────────────────────────────
def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


# ── FastAPI dependencies ──────────────────────────────────────
async def get_current_user_token(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> TokenData:
    """Extract and validate JWT from Authorization header."""
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return decode_token(credentials.credentials)


async def get_current_user(
    token: TokenData = Depends(get_current_user_token),
    db: AsyncSession = Depends(get_db),
):
    """Load the full user object from the database."""
    from models.user import User
    result = await db.execute(
        select(User).where(User.id == token.user_id, User.is_active == True)
    )
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
        )
    return user


async def require_authenticated(
    token: TokenData = Depends(get_current_user_token),
):
    """Lightweight auth check — just validates token, no DB call."""
    return token


# ── Optional auth (endpoints that work with or without login) ─
async def optional_auth(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> Optional[TokenData]:
    if not credentials:
        return None
    try:
        return decode_token(credentials.credentials)
    except HTTPException:
        return None
