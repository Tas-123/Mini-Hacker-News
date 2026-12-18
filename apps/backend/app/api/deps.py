from urllib.parse import urlparse

from fastapi import Depends, HTTPException, Request, status
import jwt
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import decode_access_token
from app.models.user import User


def _extract_origin(url_value: str) -> str | None:
    parsed = urlparse(url_value)
    if not parsed.scheme or not parsed.netloc:
        return None
    return f"{parsed.scheme}://{parsed.netloc}".lower()


def _enforce_trusted_origin(request: Request) -> None:
    allowed = {origin.lower() for origin in settings.cors_origins_list}
    origin = request.headers.get("origin")
    if origin:
        if origin.lower() not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Untrusted request origin",
            )
        return

    referer = request.headers.get("referer")
    referer_origin = _extract_origin(referer) if referer else None
    if referer_origin and referer_origin in allowed:
        return

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Missing or untrusted request origin",
    )


def verify_csrf_origin(request: Request) -> None:
    """Validate Origin/Referer on cookie-authenticated state-changing requests."""
    if not request.cookies.get(settings.AUTH_COOKIE_NAME):
        return
    _enforce_trusted_origin(request)


def verify_request_origin(request: Request) -> None:
    """Validate Origin/Referer unconditionally (used for login CSRF protection)."""
    _enforce_trusted_origin(request)


def _extract_token(request: Request) -> str | None:
    cookie_token = request.cookies.get(settings.AUTH_COOKIE_NAME)
    if cookie_token:
        return cookie_token

    auth_header = request.headers.get("authorization")
    if auth_header and auth_header.lower().startswith("bearer "):
        return auth_header[7:].strip()

    return None


def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
) -> User:
    """Authenticate request from JWT cookie/header and verify active status in PostgreSQL."""
    token = _extract_token(request)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )

    try:
        payload = decode_access_token(token)
        user_id = int(payload.get("sub", ""))
    except (jwt.PyJWTError, ValueError, TypeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token",
        ) from exc

    user = db.scalar(select(User).where(User.id == user_id))
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )

    return user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """Ensure the authenticated user has the admin role in PostgreSQL."""
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required",
        )
    return current_user

