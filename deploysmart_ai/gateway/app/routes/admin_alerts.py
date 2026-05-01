from fastapi import APIRouter
from gateway.app.services.persona_decay import detect_decay

router = APIRouter(prefix="/api/v1/admin/alerts", tags=["admin"])


@router.get("/persona/{user_id}")
async def persona_alert(user_id: str):
    return {"decay": detect_decay(user_id)}
