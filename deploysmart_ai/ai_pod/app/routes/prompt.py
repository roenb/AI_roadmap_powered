# deploysmart_ai_web_src/backend/app/routes/prompt.py
from fastapi import APIRouter, Depends
from ..security.auth import require_user
from ..utils.logging import logger

router = APIRouter(tags=["prompt"])

@router.get("/prompt", response_model=dict)
async def get_prompt(user: dict = Depends(require_user)):
    logger.info(f"Fetching prompt for user {user['id']}")
    return {"message": "Prompt endpoint", "user_id": user['id']}
