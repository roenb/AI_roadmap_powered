import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from ..schemas.forecast import ForecastRequest, ForecastResponse
from ..dependencies.database import get_db_session
from ..services.forecast_engine import compute_forecast

logger = logging.getLogger(__name__)

# FIX 5: Router prefix set to /api to match frontend POST /api/forecast
router = APIRouter(prefix="/api", tags=["forecast"])

@router.post(
    "/forecast", 
    response_model=ForecastResponse, 
    status_code=status.HTTP_200_OK
)
async def forecast(
    req: ForecastRequest, 
    db: AsyncSession = Depends(get_db_session)
):
    """Computes a new AI impact forecast and stores the results."""
    logger.info(f"Processing forecast request for job: {req.job_title} with severity: {req.severity}")
    
    try:
        return await compute_forecast(req, db)
    except Exception as e:
        logger.error(f"Error computing forecast for {req.job_title}: {e}", exc_info=True)
        # Raise 503 if DB is down, otherwise 500
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to compute forecast due to an internal service error."
        )
