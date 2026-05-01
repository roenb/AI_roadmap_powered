from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session
from sqlalchemy import func
import logging

# Import from your actual project structure
from app.db import get_db
from app.models.gvs_survey import OccupationForecastSnapshot
from app.dependencies.database import get_db_session
from app.schemas.forecast import ForecastRequest, ForecastResponse
from app.services.forecast_engine import compute_forecast

logger = logging.getLogger(__name__)

# CORRECT PREFIX: /api/v1 (no prefix here, will be added in main.py)
router = APIRouter()

# MAIN FORECAST ENDPOINT - Used by the frontend
@router.post(
    "/forecast", 
    response_model=ForecastResponse, 
    status_code=status.HTTP_200_OK
)
async def create_forecast(
    req: ForecastRequest, 
    db: AsyncSession = Depends(get_db_session)
):
    """Computes a new AI impact forecast and stores the results."""
    logger.info(f"Processing forecast request for job: {req.job_title} with severity: {req.severity}")
    
    try:
        return await compute_forecast(req, db)
    except Exception as e:
        logger.error(f"Error computing forecast for {req.job_title}: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to compute forecast due to an internal service error."
        )

# GVS FORECAST ENDPOINTS - For occupation-based forecasts
@router.get("/gvs/forecast")
async def get_forecast(occupation: str, db: Session = Depends(get_db)):
    """Fetches forecast timeline for a specific occupation"""
    snapshots = (
        db.query(OccupationForecastSnapshot)
        .filter_by(occupation=occupation)
        .order_by(OccupationForecastSnapshot.time_bucket.asc())
        .all()
    )

    if not snapshots:
        raise HTTPException(404, "No forecast data found for that occupation")

    latest = snapshots[-1]

    return {
        "occupation": occupation,
        "severity": latest.severity_level,
        "trend": latest.trend_direction,
        "sample_size": latest.sample_size,
        "chart": latest.chart_payload,
        "timeline": [
            {
                "time": s.time_bucket.isoformat(),
                "severity": s.severity_level,
                "trend": s.trend_direction,
                "avgRisk": float(s.avg_risk or 0),
                "avgUsage": float(s.avg_ai_usage or 0)
            }
            for s in snapshots
        ]
    }

@router.get("/gvs/forecast/all")
async def get_all_forecasts(db: Session = Depends(get_db)):
    """Returns latest snapshot for all occupations"""
    sq = ( 
        db.query( 
            OccupationForecastSnapshot.occupation, 
            func.max(OccupationForecastSnapshot.time_bucket).label("latest_time_bucket") 
        ) 
        .group_by(OccupationForecastSnapshot.occupation) 
        .subquery() 
    )

    latest_snapshots = ( 
        db.query(OccupationForecastSnapshot) 
        .join( 
            sq, 
            (OccupationForecastSnapshot.occupation == sq.c.occupation) 
            & (OccupationForecastSnapshot.time_bucket == sq.c.latest_time_bucket) 
        ) 
        .all() 
    )

    return [
        {
            "occupation": s.occupation,
            "severity": s.severity_level,
            "trend": s.trend_direction,
            "chart": s.chart_payload
        }
        for s in latest_snapshots
    ]