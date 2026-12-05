"""Session cookie signing and role-based dependencies for FastAPI."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from pathlib import Path
from typing import Any

from fastapi import Depends, HTTPException, Request, Response, status

from auth_service import AuthDatabaseError, AuthenticationError, get_active_user

SESSION_COOKIE_NAME = "stocksync_session"
SHORT_SESSION_SECONDS = 30 * 60
REMEMBER_ME_SECONDS = 12 * 60 * 60

_SECRET_FILE = Path(__file__).resolve().parent / ".session_secret"
_EPHEMERAL_SECRET: bytes | None = None


def _get_session_secret() -> bytes:
    global _EPHEMERAL_SECRET
    env_secret = os.environ.get("STOCKSYNC_SESSION_SECRET", "").strip()
    if env_secret:
        return env_secret.encode("utf-8")
    if _EPHEMERAL_SECRET is not None:
        return _EPHEMERAL_SECRET
    try:
        if _SECRET_FILE.exists():
            raw = _SECRET_FILE.read_text(encoding="utf-8").strip()
            if raw:
                _EPHEMERAL_SECRET = raw.encode("utf-8")
                return _EPHEMERAL_SECRET
        generated = secrets.token_urlsafe(48)
        _SECRET_FILE.write_text(generated, encoding="utf-8")
        _EPHEMERAL_SECRET = generated.encode("utf-8")
        return _EPHEMERAL_SECRET
    except OSError:
        _EPHEMERAL_SECRET = secrets.token_bytes(32)
        return _EPHEMERAL_SECRET


def _b64_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64_decode(text: str) -> bytes:
    padding = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + padding)


def create_session_token(user_id: int | str, remember_me: bool = False) -> tuple[str, int]:
    """Create an HMAC-SHA256 signed session token and return (token, max_age)."""
    ttl = REMEMBER_ME_SECONDS if remember_me else SHORT_SESSION_SECONDS
    payload = {
        "uid": str(user_id),
        "exp": int(time.time()) + ttl,
        "nonce": secrets.token_hex(8),
    }
    payload_bytes = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    payload_b64 = _b64_encode(payload_bytes)
    sig = hmac.new(_get_session_secret(), payload_b64.encode("ascii"), hashlib.sha256).digest()
    return f"{payload_b64}.{_b64_encode(sig)}", ttl


def verify_session_token(token: str) -> str | None:
    """Verify token signature and expiration; return user_id or None."""
    if not token or "." not in token:
        return None
    parts = token.split(".", 1)
    if len(parts) != 2:
        return None
    payload_b64, sig_b64 = parts
    expected_sig = hmac.new(
        _get_session_secret(), payload_b64.encode("ascii"), hashlib.sha256
    ).digest()
    try:
        actual_sig = _b64_decode(sig_b64)
    except Exception:
        return None
    if not hmac.compare_digest(expected_sig, actual_sig):
        return None
    try:
        payload = json.loads(_b64_decode(payload_b64).decode("utf-8"))
    except Exception:
        return None
    exp = payload.get("exp")
    uid = payload.get("uid")
    if not isinstance(exp, int) or not uid or exp < int(time.time()):
        return None
    return str(uid)


def set_session_cookie(response: Response, user_id: int | str, remember_me: bool = False) -> None:
    token, max_age = create_session_token(user_id, remember_me=remember_me)
    secure_cookie = os.environ.get("STOCKSYNC_ENV", "").strip().lower() in {"staging", "production"}
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        max_age=max_age,
        httponly=True,
        samesite="lax",
        secure=secure_cookie,
        path="/",
    )


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(key=SESSION_COOKIE_NAME, path="/")


def get_current_user(request: Request) -> dict[str, Any]:
    """Resolve and validate the active user from the HttpOnly session cookie."""
    token = request.cookies.get(SESSION_COOKIE_NAME)
    user_id = verify_session_token(token or "")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )
    try:
        user = get_active_user(user_id)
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
            detail="Session is invalid or user is inactive.",
        )
    user = dict(user)
    user["role"] = str(user.get("role", "")).lower()
    return user


def require_active_user(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    """Ensure the authenticated user does not have a pending forced password change."""
    if user.get("must_change_password"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Password change required before accessing the application.",
        )
    return user


def require_admin_user(user: dict[str, Any] = Depends(require_active_user)) -> dict[str, Any]:
    """Ensure the authenticated user is an active administrator."""
    if str(user.get("role", "")).lower() != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator privileges required.",
        )
    return user
