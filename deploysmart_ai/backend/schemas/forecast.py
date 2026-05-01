from pydantic import BaseModel, Field
from typing import List, Optional

# --- Confidence and Trust Model Schemas ---

class ConfidenceMetrics(BaseModel):
    score: float = Field(..., description="Overall confidence score (0-1).")
    band_low: float = Field(..., description="Lower bound of the confidence interval.")
    band_high: float = Field(..., description="Upper bound of the confidence interval.")
    effective_sample: float = Field(..., description="Effective Sample Size (ESS) after trust weighting.")
    raw_responses: int = Field(..., description="Total number of raw survey responses.")
    trust_risk: float = Field(..., description="Trust Risk (1 - TrustScore). 0 is fully trusted.")
    sufficiency_status: str = Field(..., description="Data sufficiency status (insufficient, forming, stable).")

# --- Core API Schemas ---

class ForecastRequest(BaseModel):
    job_title: str = Field(..., description="The title of the job to forecast.")
    severity: str = Field(
        "baseline", 
        description="The severity scenario: conservative, baseline, or powerLaw."
    )
    session_id: Optional[str] = Field(None, description="Client session ID for anonymous/quasi-anonymous tracking.")
    user_state: Optional[str] = Field("anonymous", description="Identity state: anonymous, quasi, or validated.")


class ForecastResponse(BaseModel):
    risk: float = Field(..., description="Automation risk percentage (0-100).")
    wagePremium: float = Field(..., description="Expected wage premium percentage (%).")
    employmentChange: float = Field(..., description="Projected employment change percentage (%).")
    timeline: List[str] = Field(..., description="Key projected milestones.")
    sources: Optional[List[str]] = Field(default_factory=list, description="Cited research aggregates.")
    confidence: Optional[ConfidenceMetrics] = Field(None, description="Confidence metrics for the forecast.")
    personalized: Optional[bool] = Field(False, description="Whether this forecast is personalized to the user.")
    
    # Longitudinal comparison fields
    user_current_signal: Optional[float] = Field(None, description="The user's latest weighted survey signal for this metric.")
    user_vs_global_delta: Optional[float] = Field(None, description="The user's signal difference from the global aggregate.")


# --- Labor Market Insights Schemas ---

class LaborInsight(BaseModel):
    """Individual labor market metric with value and source attribution."""
    metric_value: str = Field(..., description="The metric value (e.g., '+142%', '$156,000').")
    source: str = Field(..., description="Data source attribution (e.g., 'LinkedIn, Indeed (2024)').")


class LaborInsightsResponse(BaseModel):
    """Aggregated labor market insights response."""
    ai_job_postings_yoy: LaborInsight = Field(..., description="Year-over-year AI job posting growth.")
    median_ai_salary: LaborInsight = Field(..., description="Median salary for AI-related roles.")
    ai_adoption_rate: Optional[LaborInsight] = Field(None, description="Corporate AI adoption rate.")
    skills_gap_index: Optional[LaborInsight] = Field(None, description="Skills gap severity index.")


# --- Labor Market Trends Schemas ---

class TrendingRole(BaseModel):
    """Individual trending job role data."""
    title: str = Field(..., description="Job role title.")
    growth_rate: str = Field(..., description="Year-over-year growth rate (e.g., '+78%').")
    median_salary: str = Field(..., description="Median salary for this role (e.g., '$165,000').")


class InDemandSkill(BaseModel):
    """Individual in-demand skill data."""
    skill: str = Field(..., description="Skill name (e.g., 'Python', 'Machine Learning').")
    demand_score: float = Field(..., description="Demand score (0-10 scale).")


class LaborTrendsResponse(BaseModel):
    """Labor market trends response with roles and skills."""
    trending_roles: List[TrendingRole] = Field(..., description="List of trending AI-related job roles.")
    in_demand_skills: List[InDemandSkill] = Field(..., description="List of in-demand skills with demand scores.")
    source: str = Field(..., description="Data source attribution.")


# --- GVS (Grouped Vetting System) Forecast Schemas ---

class TimelineSnapshot(BaseModel):
    """Individual timeline snapshot from GVS forecast data."""
    time: str = Field(..., description="ISO timestamp of the snapshot.")
    severity: str = Field(..., description="Severity level at this time.")
    trend: str = Field(..., description="Trend direction (rising, stable, falling).")
    avgRisk: float = Field(..., description="Average automation risk at this time.")
    avgUsage: float = Field(..., description="Average AI usage at this time.")


class GVSForecastResponse(BaseModel):
    """GVS forecast response for a specific occupation."""
    occupation: str = Field(..., description="The occupation being forecasted.")
    severity: str = Field(..., description="Current severity level.")
    trend: str = Field(..., description="Current trend direction.")
    sample_size: int = Field(..., description="Number of responses in the sample.")
    chart: Optional[dict] = Field(None, description="Chart configuration payload.")
    timeline: List[TimelineSnapshot] = Field(..., description="Historical timeline of forecast snapshots.")


class GVSForecastSummary(BaseModel):
    """Summary of latest forecast for an occupation (used in /all endpoint)."""
    occupation: str = Field(..., description="The occupation name.")
    severity: str = Field(..., description="Latest severity level.")
    trend: str = Field(..., description="Latest trend direction.")
    chart: Optional[dict] = Field(None, description="Chart configuration payload.")


class GVSAllForecastsResponse(BaseModel):
    """Response for all occupations' latest forecasts."""
    forecasts: List[GVSForecastSummary] = Field(..., description="List of latest forecasts for all occupations.")
    total_occupations: int = Field(..., description="Total number of occupations tracked.")
    last_updated: Optional[str] = Field(None, description="ISO timestamp of last data update.")