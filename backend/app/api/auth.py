"""Authentication endpoints.

POST /auth/register  — create account, return JWT
POST /auth/login     — verify credentials, return JWT
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db.models import User
from app.db.session import get_db

logger = logging.getLogger(__name__)
router = APIRouter()


# ── Request / Response models ─────────────────────────────────────────────────

class RegisterRequest(BaseModel):
    username: str
    display_name: str
    password: str
    email: Optional[str] = None
    native_lang: str = "hi"
    avatar: str = "bear"
    age: Optional[int] = None  # learner age 6-16


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: int
    display_name: str
    native_lang: str
    avatar: str
    age: Optional[int] = None


# ── Helpers ───────────────────────────────────────────────────────────────────

def _hash_password(plain: str) -> str:
    """Hash password with bcrypt directly (bypasses passlib which is incompatible with bcrypt>=4)."""
    import bcrypt  # noqa: PLC0415
    return bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def _verify_password(plain: str, hashed: str) -> bool:
    try:
        import bcrypt  # noqa: PLC0415
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
    except Exception:  # noqa: BLE001
        return False


def _create_access_token(user: User) -> str:
    """Create a signed JWT for the given user."""
    try:
        from jose import jwt  # noqa: PLC0415
    except ImportError as exc:
        raise RuntimeError("python-jose is required for JWT generation.") from exc

    settings = get_settings()
    expire = datetime.utcnow() + timedelta(minutes=settings.access_token_expire_minutes)
    payload = {
        "sub": str(user.id),
        "username": user.username,
        "exp": expire,
    }
    return jwt.encode(payload, settings.secret_key, algorithm="HS256")


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.post("/register", response_model=TokenResponse, status_code=201)
async def register(
    body: RegisterRequest,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """Register a new user account and return an access token."""
    # Check for duplicate username
    existing = (
        await db.execute(select(User).where(User.username == body.username))
    ).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Username '{body.username}' is already taken.",
        )

    # Check for duplicate email (if provided)
    if body.email:
        existing_email = (
            await db.execute(select(User).where(User.email == body.email))
        ).scalar_one_or_none()
        if existing_email is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            )

    user = User(
        username=body.username,
        display_name=body.display_name,
        password_hash=_hash_password(body.password),
        email=body.email,
        native_lang=body.native_lang,
        avatar=body.avatar,
        age=body.age,
        is_active=True,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    token = _create_access_token(user)
    return TokenResponse(
        access_token=token,
        user_id=user.id,
        display_name=user.display_name or user.username,
        native_lang=user.native_lang,
        avatar=user.avatar,
        age=user.age,
    )


@router.post("/login", response_model=TokenResponse)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """Authenticate with username + password and return an access token.

    Accepts the standard OAuth2 form (``application/x-www-form-urlencoded``)
    with fields ``username`` and ``password``.
    """
    user = (
        await db.execute(select(User).where(User.username == form_data.username))
    ).scalar_one_or_none()

    if user is None or not _verify_password(form_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated.",
        )

    token = _create_access_token(user)
    return TokenResponse(
        access_token=token,
        user_id=user.id,
        display_name=user.display_name or user.username,
        native_lang=user.native_lang,
        avatar=user.avatar,
        age=user.age,
    )
