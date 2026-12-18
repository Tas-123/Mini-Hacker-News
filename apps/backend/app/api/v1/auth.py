import ipaddress

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.api.deps import (
    get_current_user,
    require_admin,
    verify_csrf_origin,
    verify_request_origin,
)
from app.core.config import settings
from app.core.database import get_db
from app.core.security import (
    create_access_token,
    login_rate_limiter,
    verify_password,
)
from app.models.user import User
from app.schemas.auth import AuthResponse, LoginRequest, UserPublic

router = APIRouter(prefix="/auth", tags=["auth"])


def _client_key(request: Request) -> str:
    """Resolve the rate-limit client key.

    Behind Nginx every request arrives from the proxy container IP, so the
    real client IP is read from the X-Real-IP header — but only when the
    direct peer is a non-loopback private address (the Compose nginx hop).
    Loopback (local dev) and public peers cannot smuggle a forged header.
    """
    peer = request.client.host if request.client else None
    if peer:
        try:
            peer_ip = ipaddress.ip_address(peer)
            if not peer_ip.is_loopback and peer_ip.is_private:
                real_ip = request.headers.get("x-real-ip")
                if real_ip:
                    try:
                        ipaddress.ip_address(real_ip.strip())
                        return real_ip.strip()
                    except ValueError:
                        pass
        except ValueError:
            pass
    return peer or "unknown"


@router.post(
    "/login",
    response_model=AuthResponse,
    dependencies=[Depends(verify_request_origin)],
)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    """Authenticate user via Argon2 and issue an HttpOnly JWT cookie."""
    client_ip = _client_key(request)
    if login_rate_limiter.is_limited(client_ip):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many login attempts. Please try again later.",
        )

    identifier = payload.identifier.strip()
    user = db.scalar(
        select(User).where(
            or_(User.email == identifier.lower(), User.username == identifier)
        )
    )

    if user is None or not user.is_active or not verify_password(payload.password, user.hashed_password):
        login_rate_limiter.record_failure(client_ip)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )

    login_rate_limiter.reset(client_ip)
    token = create_access_token(subject=str(user.id), role=user.role)
    response.set_cookie(
        key=settings.AUTH_COOKIE_NAME,
        value=token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.AUTH_COOKIE_SAMESITE,
        path="/api",
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )

    return AuthResponse(
        user=UserPublic.model_validate(user),
        message="Login successful",
    )


@router.post("/logout", dependencies=[Depends(verify_csrf_origin)])
def logout(response: Response):
    """Clear the HttpOnly authentication cookie using matching attributes."""
    response.delete_cookie(
        key=settings.AUTH_COOKIE_NAME,
        path="/api",
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.AUTH_COOKIE_SAMESITE,
    )
    return {"message": "Logged out"}


@router.get("/me", response_model=UserPublic)
def get_me(current_user: User = Depends(get_current_user)):
    """Return the currently authenticated user's public profile."""
    return UserPublic.model_validate(current_user)


@router.get("/admin-check", response_model=UserPublic)
def admin_check(admin_user: User = Depends(require_admin)):
    """Verify active admin session authorization."""
    return UserPublic.model_validate(admin_user)

