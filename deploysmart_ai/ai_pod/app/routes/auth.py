# ai_pod/app/security/auth.py
# Real JWT-based authentication (Layer 2 / AI-Pod side)
# Uses environment variable JWT_SECRET for security
# Raises proper HTTP 401 on any auth failure

import os
import jwt
from typing import Dict, Any, Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel

# ────────────────────────────────────────────────────────────────
# SECURITY: Load JWT secret from environment ONLY
# Fail-fast on startup if missing or too weak
# ────────────────────────────────────────────────────────────────
SECRET_KEY = os.getenv("JWT_SECRET")
if not SECRET_KEY or len(SECRET_KEY) < 32:
    raise SystemExit(
        "FATAL: JWT_SECRET environment variable not set or too short (<32 chars). "
        "Cannot start AI-Pod without secure JWT secret."
    )

ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")

# OAuth2 scheme pointing to the Gateway's verification endpoint
# auto_error=False so we can handle missing token gracefully
OAUTH2_SCHEME = OAuth2PasswordBearer(
    tokenUrl="/api/session/verify-slug",
    auto_error=False
)


def get_secret_key() -> str:
    """Return the JWT secret key (used by other modules if needed)."""
    return SECRET_KEY


class UserData(BaseModel):
    """Decoded user payload from JWT."""
    id: str
    email: str
    region: Optional[str] = None
    session_id: Optional[str] = None  # Session ID embedded in token


def decode_jwt_token(token: str) -> Dict[str, Any]:
    """
    Decode and verify JWT token.
    Raises HTTPException on any validation failure.
    """
    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            options={"require": ["exp", "iat"]}  # enforce expiration & issued-at
        )

        # Minimal required claims validation
        if not payload.get("id") or not payload.get("email"):
            raise jwt.InvalidTokenError("Token missing essential claims (id/email)")

        return payload

    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except jwt.InvalidTokenError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid authentication token: {str(e)}",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Authentication error: {str(e)}",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def require_user(token: Optional[str] = Depends(OAUTH2_SCHEME)) -> Dict[str, Any]:
    """
    FastAPI dependency to enforce authentication.
    Returns decoded user payload or raises 401.
    Handles missing token gracefully.
    """
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return decode_jwt_token(token)