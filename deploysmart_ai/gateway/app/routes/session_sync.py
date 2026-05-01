from fastapi import APIRouter, Depends
from .auth import get_current_user
import logging

router = APIRouter(prefix="/api/session", tags=["session"])
logger = logging.getLogger(__name__)

@router.get("/status")
async def get_session_status(current_user: dict = Depends(get_current_user)):
    """
    Gateway bridge: Synchronizes growth flags (lottery, invites) for the UI.
    """
    # Mocking growth logic flags for the frontend fabric
    return {
        "isAuthenticated": True,
        "lotteryWinner": False,
        "inviteUnlock": True,
        "user_id": current_user.get("id")
    }