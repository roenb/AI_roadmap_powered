# ai_pod/app/security/auth.py
# Minimal placeholder to unblock startup
# Replace with your real JWT / auth logic later

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel
import os

# Fake secret key - replace with real one from env or secret manager
SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-change-me-in-production")
ALGORITHM = "HS256"

# Minimal user data model
class UserData(BaseModel):
    user_id: str
    email: str | None = None
    # add other fields your app actually needs (roles, is_active, etc.)

# OAuth2 scheme (token in Authorization: Bearer ...)
OAUTH2_SCHEME = OAuth2PasswordBearer(tokenUrl="token")

# Dependency to get current user from token
# This is a placeholder - real version would decode JWT and fetch user
async def require_user(token: str = Depends(OAUTH2_SCHEME)) -> UserData:
    """
    Placeholder: in real code this would validate JWT and return user info.
    For now we just return a fake user so the app starts.
    """
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},  # FIXED: straight quotes
        )
    
    # Fake successful authentication (customize via env if needed)
    fake_user_id = os.getenv("FAKE_USER_ID", "placeholder-user-123")
    fake_email = os.getenv("FAKE_USER_EMAIL", "user@example.com")
    
    return UserData(
        user_id=fake_user_id,
        email=fake_email
    )

# Optional exports your __init__.py already uses
def get_secret_key() -> str:
    return SECRET_KEY

def decode_jwt_token(token: str) -> dict:
    # dummy - real version would use jwt.decode(...)
    return {"sub": "placeholder"}

__all__ = [
    "get_secret_key",
    "ALGORITHM",
    "require_user",
    "UserData",
    "OAUTH2_SCHEME",
    "decode_jwt_token",
]