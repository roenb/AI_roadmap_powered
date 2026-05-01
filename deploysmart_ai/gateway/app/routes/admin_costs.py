from fastapi import APIRouter
from app.services.cost_tracker import get_costs

router = APIRouter(prefix="/api/v1/admin/costs")

@router.get("")
async def costs():
    return get_costs()