import logging
from fastapi import APIRouter, status
from ..schemas.forecast import LaborInsightsResponse

logger = logging.getLogger(__name__)

# FIX 5: Router prefix set to /api/labor to match frontend GET /api/labor/insights
router = APIRouter(prefix="/api/labor", tags=["labor"])

@router.get(
    "/insights", 
    response_model=LaborInsightsResponse, 
    status_code=status.HTTP_200_OK
)
async def labor_insights():
    """Provides static, aggregated labor market insights metrics (non-database call)."""
    logger.info("Serving static labor insights data.")
    
    # FIX 5: Return the static JSON structure requested by the user
    return {
        "ai_job_postings_yoy": {
            "metric_value": "+38%",
            "source": "LinkedIn Economic Graph 2024"
        },
        "median_ai_salary": {
            "metric_value": "$156,000",
            "source": "Levels.fyi / Glassdoor"
        }
    }
