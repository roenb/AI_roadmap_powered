# deploysmart_ai_web_src/backend/app/routes/form.py
from fastapi import APIRouter, Depends
from ..security.auth import require_user
from ..utils.logging import logger

router = APIRouter(tags=["form"])

@router.get("/form", response_model=dict)
async def get_form(user: dict = Depends(require_user)):
    logger.info(f"Fetching form data for user {user['id']}")
    return {"message": "Form endpoint", "user_id": user['id']}
