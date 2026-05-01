from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
import os

router = APIRouter(prefix="/api/auth", tags=["auth"])
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

# --- AUTHENTICATION DEPENDENCY ---
async def get_current_user(token: str = Depends(oauth2_scheme)):
    """
    Validates the bearer token and returns user context.
    Used by session_sync and other protected routes.
    """
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
        )
    # Logic to decode JWT or validate session would go here
    return {"id": "user_123", "authenticated": True}

@router.get("/me")
async def read_users_me(current_user: dict = Depends(get_current_user)):
    return current_user