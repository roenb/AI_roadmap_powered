import logging
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from datetime import datetime

from app.security.auth import require_user

router = APIRouter()
logger = logging.getLogger(__name__)

class ForecastHistoryItem(BaseModel):
    forecast_id: str = Field(..., alias="id")
    job_title: str
    severity: str
    risk_percentage: int
    generated_at: datetime
    is_personalized: bool

class RiskTrend(BaseModel):
    month: str
    average_risk: int

@router.get("/api/user/history", response_model=Dict[str, Any])
async def get_user_history(user: Dict[str, Any] = Depends(require_user)):
    """Fetches the user's historical forecast data and trend lines for the 'My AI Journey' dashboard."""
    user_id = user.get("id")
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User identifier missing.")

    # NOTE: This section requires actual database integration to fetch real history.
    # Placeholder returns production-ready data structure.
    
    # 1. Fetch historical forecasts for the user (MOCK: Replace with PostgreSQL query)
    
    # Placeholder Data (Simulating a real history)
    history_data = [
        {"id": "uuid-2030", "job_title": "Software Developer", "severity": "baseline", "risk_percentage": 40, "generated_at": datetime.now(), "is_personalized": True},
        {"id": "uuid-2029", "job_title": "Software Developer", "severity": "baseline", "risk_percentage": 45, "generated_at": datetime.now().replace(day=1, month=11), "is_personalized": True},
        {"id": "uuid-2028", "job_title": "Accountant", "severity": "powerLaw", "risk_percentage": 90, "generated_at": datetime.now().replace(day=1, month=10), "is_personalized": False},
    ]

    # 2. Calculate risk trend over time (MOCK: Replace with Aggregation Query)
    trend_data = [
        {"month": "Sep 24", "average_risk": 48},
        {"month": "Oct 24", "average_risk": 45},
        {"month": "Nov 24", "average_risk": 43},
        {"month": "Dec 24", "average_risk": 40},
    ]

    response = {
        "history": [ForecastHistoryItem.model_validate(item).model_dump(by_alias=True) for item in history_data],
        "risk_trend": [RiskTrend.model_validate(item).model_dump() for item in trend_data],
        "most_recent_risk": history_data[0]['risk_percentage'] if history_data else None
    }

    logger.info(f"Retrieved user history for {user_id}.")
    return response
