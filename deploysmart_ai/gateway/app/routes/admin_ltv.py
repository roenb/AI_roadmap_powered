from fastapi import APIRouter
from app.services.ltv_forecaster import forecast_ltv

router = APIRouter(prefix="/api/v1/admin/ltv", tags=["admin"])


@router.post("")
async def ltv(payload: dict):
    return {
        "ltv": forecast_ltv(payload["price"], payload["churn_risk"])
    }
