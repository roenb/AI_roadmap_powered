# deploysmart_ai_web_src/backend/app/routes/audit.py
from fastapi import APIRouter, Depends
from ..security.auth import require_user
from ..utils.logging import logger

router = APIRouter(tags=["audit"])

@router.get("/audit", response_model=dict)
async def get_audit(user: dict = Depends(require_user)):
    logger.info(f"Fetching audit data for user {user['id']}")
    return {"message": "Audit endpoint", "user_id": user['id']}
