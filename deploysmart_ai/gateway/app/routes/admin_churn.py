from fastapi import APIRouter
from gateway.app.services.churn_predictor import predict_churn

router = APIRouter(prefix="/api/v1/admin/churn", tags=["admin"])


@router.post("")
async def churn_score(payload: dict):
    return {
        "churn_risk": predict_churn(
            payload.get("persona"),
            payload.get("cohort_decay", {}),
            payload.get("attribution_count", 0)
        )
    }
