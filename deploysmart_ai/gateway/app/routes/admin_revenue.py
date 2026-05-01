from fastapi import APIRouter
from gateway.app.services.revenue_mapper import revenue_by_attribution

router = APIRouter(prefix="/api/v1/admin/revenue", tags=["admin"])


@router.get("/{attribution_id}")
async def revenue(attribution_id: str):
    return {"revenue": revenue_by_attribution(attribution_id)}
