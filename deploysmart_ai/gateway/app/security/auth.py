# gateway/app/security/auth.py

import os
import logging
from datetime import datetime, timedelta
from typing import Any, Dict, Optional, Union

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import jwt  # from python-jose
from jose.exceptions import JWTError, ExpiredSignatureError
from pydantic import BaseModel, EmailStr

logger = logging.getLogger(__name__)

# ─────────────────────────────
# Core JWT Configuration
# ─────────────────────────────

SECRET_KEY = os.getenv("JWT_SECRET")
if not SECRET_KEY or len(SECRET_KEY) < 32:
    # Fail hard at startup if the secret is not secure
    raise SystemExit("FATAL: JWT_SECRET environment variable not set or too short. Cannot start.")

ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")

# Default access token lifetime (e.g. magic-link / session tokens)
DEFAULT_ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "120"))

# Used by FastAPI dependency injection for bearer tokens
# NOTE: tokenUrl points to the magic-session verification endpoint
OAUTH2_SCHEME = OAuth2PasswordBearer(
    tokenUrl="/api/session/verify-slug",
    auto_error=False,
)


def get_secret_key() -> str:
    return SECRET_KEY


# ─────────────────────────────
# Data Models
# ─────────────────────────────

class UserData(BaseModel):
    """
    Canonical shape for user info inside JWTs.
    Not all fields are mandatory for every token type.
    """
    id: Optional[str] = None
    email: EmailStr
    region: Optional[str] = None
    session_id: Optional[str] = None


# ─────────────────────────────
# Token Creation
# ─────────────────────────────

def create_access_token(
    data: Union[Dict[str, Any], UserData],
    expires_delta: Optional[timedelta] = None,
) -> str:
    """
    Create a signed JWT access token.

    `data` may be:
      - A plain dict (e.g. {"id": "...", "email": "...", "session_id": "..."})
      - A UserData instance

    We normalize the payload to always include at least:
      - id (or fall back to `sub` if provided)
      - email
      - optional: region, session_id
    """
    if isinstance(data, UserData):
        payload = data.dict(exclude_unset=True)
    else:
        payload = dict(data)

    # Normalize id/sub so downstream code can rely on `id`
    user_id = payload.get("id") or payload.get("sub")
    email = payload.get("email")

    if not email:
        raise ValueError("create_access_token: 'email' is required in payload")

    # Base claims
    to_encode: Dict[str, Any] = {
        "email": email,
    }

    if user_id:
        to_encode["id"] = user_id
        # Also store in `sub` for standards-compliant tokens
        to_encode["sub"] = user_id

    # Optional extras
    if "region" in payload and payload["region"] is not None:
        to_encode["region"] = payload["region"]
    if "session_id" in payload and payload["session_id"] is not None:
        to_encode["session_id"] = payload["session_id"]

    # Expiration
    if expires_delta is None:
        expires_delta = timedelta(minutes=DEFAULT_ACCESS_TOKEN_EXPIRE_MINUTES)

    now = datetime.utcnow()
    expire = now + expires_delta

    to_encode.update(
        {
            "iat": int(now.timestamp()),
            "exp": int(expire.timestamp()),
        }
    )

    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    logger.debug("Created access token for %s (id=%s)", email, user_id)
    return encoded_jwt


# ─────────────────────────────
# Token Decoding / Validation
# ─────────────────────────────

def decode_jwt_token(token: str) -> Dict[str, Any]:
    """
    Decode and verify a JWT, returning the payload.

    Normalizes:
      - If `id` is missing but `sub` is present, sets `id = sub`.

    Raises HTTPException(401) if the token is invalid or expired.
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        logger.debug("Decoded JWT payload: %s", payload)

        # Normalize id/sub
        if "id" not in payload and "sub" in payload:
            payload["id"] = payload["sub"]

        # Minimal validation: we *must* have an email
        if not payload.get("email"):
            raise JWTError("Token missing 'email' claim")

        return payload

    except ExpiredSignatureError:
        logger.info("JWT expired")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except JWTError as e:
        logger.warning("JWT decode error: %s", e)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid authentication token: {e}",
            headers={"WWW-Authenticate": "Bearer"},
        )


# ─────────────────────────────
# FastAPI Dependency
# ─────────────────────────────

async def require_user(token: str = Depends(OAUTH2_SCHEME)) -> Dict[str, Any]:
    """
    FastAPI dependency to enforce authentication using a Bearer JWT.

    Returns the decoded payload (with normalized id/email), or raises 401.
    """
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return decode_jwt_token(token)