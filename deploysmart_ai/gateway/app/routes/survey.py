from fastapi import APIRouter, Depends, HTTPException
from typing import Dict, Any
# FIX: Use relative import to avoid ModuleNotFoundError: No module named 'gateway'
from ..services.survey_processor import process_survey
from ..security.auth import require_user

router = APIRouter(tags=["survey"])

@router.post("/")
async def submit_survey(
    payload: Dict[str, Any],
    user: Dict[str, Any] = Depends(require_user)
):
    """Processes a user's AI Readiness survey signals."""
    try:
        # user_id is extracted from the auth dependency
        user_id = user.get("id") or user.get("email")
        result = await process_survey(user_id, payload)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
