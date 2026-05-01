# deploysmart_ai_web_src/backend/app/routes/export.py
from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from ..security.auth import require_user
from ..utils.logging import logger

router = APIRouter(tags=["export"])

@router.get("/export", response_model=dict)
async def export_data(user: dict = Depends(require_user)):
    logger.info(f"Exporting data for user {user['id']}")
    return {"message": "Export endpoint", "user_id": user['id']}
