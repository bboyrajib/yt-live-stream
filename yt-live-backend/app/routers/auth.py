from fastapi import APIRouter, HTTPException, status, Depends
from app.schemas import LoginRequest, TokenResponse, RefreshRequest
from app.core.security import (
    verify_password, create_access_token, create_refresh_token, decode_token
)
from app.config import settings

router = APIRouter(tags=["auth"])


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest):
    if body.username != settings.ADMIN_USERNAME or \
       not verify_password(body.password, _hashed_admin_password()):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )
    payload = {"sub": body.username}
    return TokenResponse(
        access_token=create_access_token(payload),
        refresh_token=create_refresh_token(payload),
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh(body: RefreshRequest):
    payload = decode_token(body.refresh_token)
    if not payload or payload.get("type") != "refresh":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")
    new_payload = {"sub": payload["sub"]}
    return TokenResponse(
        access_token=create_access_token(new_payload),
        refresh_token=create_refresh_token(new_payload),
    )


# Lazy-hash the admin password once on first request to avoid startup cost
_cached_hash: str | None = None


def _hashed_admin_password() -> str:
    global _cached_hash
    if _cached_hash is None:
        from app.core.security import hash_password
        _cached_hash = hash_password(settings.ADMIN_PASSWORD)
    return _cached_hash
