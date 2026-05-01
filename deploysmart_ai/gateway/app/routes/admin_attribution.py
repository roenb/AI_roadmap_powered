from fastapi import APIRouter
from gateway.app.services.multi_touch_attribution import get_touches

router = APIRouter(prefix="/api/v1/admin/attribution", tags=["admin"])


@router.get("/{attribution_id}")
async def attribution(attribution_id: str):
    return get_touches(attribution_id)
