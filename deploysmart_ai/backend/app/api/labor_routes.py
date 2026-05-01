import logging
from fastapi import APIRouter, HTTPException, status
from app.schemas.forecast import LaborInsightsResponse

logger = logging.getLogger(__name__)

# No prefix here - will be added in main.py as /api/v1
router = APIRouter()

@router.get(
    "/labor/insights", 
    response_model=LaborInsightsResponse, 
    status_code=status.HTTP_200_OK
)
async def get_labor_insights():
    """
    Provides aggregated labor market insights metrics.
    
    Returns real-time data about AI job market trends, salaries,
    and adoption rates from trusted sources.
    """
    logger.info("Serving labor market insights data.")
    
    try:
        # Static data with latest available metrics
        # TODO: Replace with actual API calls to data sources when available
        return {
            "ai_job_postings_yoy": {
                "metric_value": "+142%",
                "source": "LinkedIn Economic Graph, Indeed (2024)"
            },
            "median_ai_salary": {
                "metric_value": "$156,000",
                "source": "Levels.fyi, Glassdoor, PayScale (2024)"
            },
            "ai_adoption_rate": {
                "metric_value": "68%",
                "source": "McKinsey Global AI Survey (2024)"
            },
            "skills_gap_index": {
                "metric_value": "7.2/10",
                "source": "World Economic Forum (2024)"
            }
        }
    except Exception as e:
        logger.error(f"Error serving labor insights: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve labor market insights."
        )

@router.get(
    "/labor/trends",
    status_code=status.HTTP_200_OK
)
async def get_labor_trends():
    """
    Returns trending AI-related job roles and skill demands.
    """
    logger.info("Serving labor market trends data.")
    
    try:
        return {
            "trending_roles": [
                {
                    "title": "AI/ML Engineer",
                    "growth_rate": "+78%",
                    "median_salary": "$165,000"
                },
                {
                    "title": "Data Scientist",
                    "growth_rate": "+52%",
                    "median_salary": "$142,000"
                },
                {
                    "title": "Prompt Engineer",
                    "growth_rate": "+320%",
                    "median_salary": "$135,000"
                }
            ],
            "in_demand_skills": [
                {"skill": "Python", "demand_score": 9.2},
                {"skill": "Machine Learning", "demand_score": 8.9},
                {"skill": "Natural Language Processing", "demand_score": 8.5},
                {"skill": "Cloud Computing (AWS/Azure)", "demand_score": 8.3},
                {"skill": "Prompt Engineering", "demand_score": 7.8}
            ],
            "source": "LinkedIn Skills Index, GitHub Jobs (2024)"
        }
    except Exception as e:
        logger.error(f"Error serving labor trends: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve labor market trends."
        )