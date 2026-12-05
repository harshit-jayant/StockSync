"""Authentication and profile endpoints for StockSync."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel

from auth_service import (
    AuthDatabaseError,
    AuthenticationError,
    LoginLockedError,
    authenticate_user,
    change_password,
    get_active_user,
    update_profile,
)
from backend.security import (
    clear_session_cookie,
    get_current_user,
    set_session_cookie,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])


class LoginRequest(BaseModel):
    email: str
    password: str
    remember_me: bool = False


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str


class UpdateProfileRequest(BaseModel):
    full_name: str
    email: str
    avatar_url: str | None = None


def _normalize_user(user: dict) -> dict:
    safe_user = dict(user)
    safe_user["role"] = str(safe_user.get("role", "")).lower()
    return safe_user


@router.post("/login")
def login(payload: LoginRequest, response: Response):
    try:
        user = authenticate_user(payload.email, payload.password)
    except LoginLockedError as exc:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(exc),
        ) from exc
    except AuthenticationError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        ) from exc
    except AuthDatabaseError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    set_session_cookie(response, user["id"], remember_me=payload.remember_me)
    return {"user": _normalize_user(user)}


@router.post("/logout")
def logout(response: Response):
    clear_session_cookie(response)
    return {"ok": True}


@router.get("/me")
def me(user: dict = Depends(get_current_user)):
    return {"user": user}


@router.patch("/profile")
def edit_profile(
    payload: UpdateProfileRequest,
    user: dict = Depends(get_current_user),
):
    try:
        updated_user = update_profile(
            user["id"],
            payload.full_name,
            payload.email,
            avatar_url=payload.avatar_url,
        )
    except AuthenticationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except AuthDatabaseError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    return {"user": _normalize_user(updated_user)}


@router.post("/change-password")
def update_password(
    payload: ChangePasswordRequest,
    user: dict = Depends(get_current_user),
):
    try:
        change_password(
            user["id"], payload.current_password, payload.new_password
        )
        updated_user = get_active_user(user["id"])
    except AuthenticationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except AuthDatabaseError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    return {"user": _normalize_user(updated_user)}
