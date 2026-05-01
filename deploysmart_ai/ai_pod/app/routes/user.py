from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from typing import Dict, Any
import os

from ..security.auth import require_user
from ..utils.logging import logger

# --- Mocks --- 
async def mock_save_user_preference(user_id: str, preference_key: str, value: Any) -> bool:
    """Mocks saving a user preference to the database."""
    logger.info(f"[DB MOCK] Saving preference for {user_id}: {preference_key}={value}")
    # In production, this would be an async ORM call
    return True

# --- Pydantic Models ---
class PreferenceUpdateBody(BaseModel):
    preferred_language: str = Field(..., description="The user's preferred language code (e.g., 'en', 'fr').")

# --- Router ---
router = APIRouter(prefix="/api/user", tags=["user"])

@router.post("/preferences", status_code=status.HTTP_200_OK)
async def update_user_preferences(
    body: PreferenceUpdateBody,
    user: Dict[str, Any] = Depends(require_user)
):
    """Endpoint to update user-specific preferences, such as language."""
    user_id = user.get("id") or user.get("email")
    language_code = body.preferred_language.lower()
    
    if not language_code or len(language_code) > 10:
        raise HTTPException(status_code=400, detail="Invalid language code provided.")

    # In a real system, you would update the user record in Postgres/MySQL
    success = await mock_save_user_preference(user_id, 'preferred_language', language_code)

    if not success:
        raise HTTPException(status_code=500, detail="Failed to save preference to database.")

    logger.info(f"User {user_id} updated language preference to {language_code}.")
    return {"status": "success", "message": "Preferences updated."}
