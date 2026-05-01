import logging
import math
from typing import Dict, List, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from ..schemas.forecast import ForecastRequest, ForecastResponse, ConfidenceMetrics
from ..models.occupation import Occupation
from ..models.forecast_run import ForecastRun
from ..models.forecast_metric import ForecastMetric
from ..models.survey_answer import SurveyAnswer
from ..models.survey_response import SurveyResponse

logger = logging.getLogger(__name__)

# --- Core Constants and Formulas ---

SCENARIOS: Dict[str, Dict[str, Any]] = {
    "conservative": {"k": 0.35, "baseAlpha": 0.6, "timeline": [
        "Low automation today (Task Augmentation)",
        "Tool augmentation phase (Productivity Gains)",
        "Partial task displacement (Niche Roles Evolve)",
        "Human-AI co-ownership (Long-term Stability)"
    ]},
    "baseline": {"k": 0.55, "baseAlpha": 1.0, "timeline": [
        "Tool augmentation phase (Moderate Disruption)",
        "Partial task displacement (Skill Restructuring)",
        "Significant role transformation (Co-ownership)",
        "New AI-native roles dominate (High Up-skilling Required)"
    ]},
    "powerLaw": {"k": 0.75, "baseAlpha": 1.6, "timeline": [
        "Initial shock (Rapid Displacement)",
        "Market chaos and volatility (Massive Skill Shift)",
        "Industry consolidation (AI-First Operations)",
        "Return-to-neutrality (New Market Equilibrium)"
    ]},
}

STATIC_DATA: Dict[str, Dict[str, float | str]] = {
    "Software Developer": {
        "conservative": 42.0, "baseline": 65.0, "powerLaw": 88.0, 
        "wage_premium": 18.0, "employment_change": -7.0,
        "source": "McKinsey 2023 / WEF Future of Jobs"
    },
    "Data Analyst": {
        "conservative": 30.0, "baseline": 55.0, "powerLaw": 80.0,
        "wage_premium": 12.0, "employment_change": -5.0,
        "source": "OECD 2024 / BLS"
    },
    "__default__": {
        "conservative": 35.0, "baseline": 50.0, "powerLaw": 75.0,
        "wage_premium": 10.0, "employment_change": 0.0,
        "source": "Industry Aggregates"
    }
}

# Base trust weights for Effective Sample Size (ESS) calculation
BASE_TRUST = {
    "anonymous": 0.3,
    "quasi": 0.6,
    "validated": 1.0
}

# --- Core Blending and Confidence Functions ---

def calculate_confidence(
    raw_responses: int,
    effective_sample: float,
    p_hat: float  # The blended mean probability
) -> ConfidenceMetrics:
    """Calculates statistical confidence bands based on ESS and Wilson-like interval."""
    
    # 1. Trust Risk
    trust_risk_score = 1 - (effective_sample / raw_responses) if raw_responses > 0 else 1.0
    
    # 2. Sufficiency Status
    if effective_sample < 50: sufficiency_status = "insufficient"
    elif effective_sample < 300: sufficiency_status = "forming"
    else: sufficiency_status = "stable"
    
    # 3. Confidence Score (based on ESS)
    z = 1.96  # 95% CI Z-score
    if effective_sample < 10:
        margin = 0.25 # Wide default margin for tiny samples
    else:
        # Wilson-like interval for binary data, approximated for probability
        margin = z * math.sqrt((p_hat * (1 - p_hat)) / effective_sample)
        
    band_low = max(0.0, p_hat - margin)
    band_high = min(1.0, p_hat + margin)
    
    # Use the inverse of the margin as the score (higher margin = lower confidence)
    # Normalized confidence score based on the interval width
    confidence_score = 1.0 - (margin * 2)

    return ConfidenceMetrics(
        score=max(0.0, confidence_score), # clamp to 0
        band_low=band_low,
        band_high=band_high,
        effective_sample=effective_sample,
        raw_responses=raw_responses,
        trust_risk=trust_risk_score,
        sufficiency_status=sufficiency_status
    )


def blend_metric(
    research_value: float,
    survey_aggregate_value: float,
    effective_sample_size: float
) -> float:
    """Blends research prior with user signal based on sample sufficiency."""
    
    # Define Beta (influence of survey signal)
    # Sufficiency starts at 0.05 influence and caps at 0.75
    sufficiency_factor = min(0.75, effective_sample_size / 300)
    beta = max(0.05, sufficiency_factor)
    
    # FinalValue = R * (1 - beta) + U * beta
    final_value = research_value * (1 - beta) + survey_aggregate_value * beta
    return final_value


# --- Main Service Logic ---

async def get_occupation_and_baseline(
    db: AsyncSession,
    job_title: str,
    severity: str
) -> Dict[str, Any]:
    """Retrieves occupation, calculates metrics based on severity, and returns static data."""
    
    # Placeholder: In a real system, this would query the `occupation_baselines` table
    result = await db.execute(
        select(Occupation).where(Occupation.title == job_title)
    )
    occupation = result.scalars().first()
    
    if not occupation:
        occupation = Occupation(title=job_title, category="Uncategorized")
        db.add(occupation)
        await db.flush()
        logger.info(f"Created new placeholder occupation: {job_title}")
        
    data = STATIC_DATA.get(job_title, STATIC_DATA["__default__"])
    
    # Apply severity multiplier adjustments to research baseline
    scenario_params = SCENARIOS[severity]
    research_risk = float(data[severity])
    research_wage = float(data["wage_premium"]) * (1 + scenario_params["baseAlpha"] * 0.1)
    research_employment = float(data["employment_change"]) * (1 - scenario_params["baseAlpha"] * 0.05)
    
    baseline = {
        "automation_risk": round(research_risk, 2),
        "wage_premium": round(research_wage, 2),
        "employment_change": round(research_employment, 2),
        "source": data["source"]
    }
    
    # Mock Survey Aggregates for demo purposes (n_eff = 180, raw = 412)
    survey_risk_signal = research_risk * (1 - (scenario_params["baseAlpha"] * 0.15)) # 15% lower risk perception
    effective_sample = 184.2
    raw_responses = 412

    # Blended Risk
    blended_risk = blend_metric(research_risk / 100, survey_risk_signal / 100, effective_sample) * 100
    
    # Confidence
    confidence_metrics = calculate_confidence(raw_responses, effective_sample, blended_risk / 100)

    return {
        "occupation_id": occupation.id,
        "baseline": baseline,
        "timeline": scenario_params["timeline"],
        "blended_risk": blended_risk,
        "confidence": confidence_metrics
    }


async def compute_forecast(
    req: ForecastRequest, 
    db: AsyncSession
) -> ForecastResponse:
    """Main function to compute and store the forecast result in the database."""
    
    result = await get_occupation_and_baseline(
        db, 
        req.job_title, 
        req.severity
    )
    
    baseline = result["baseline"]
    blended_risk = result["blended_risk"]
    confidence = result["confidence"]
    
    # 1. Store the ForecastRun record
    forecast = ForecastRun(
        occupation_id=result["occupation_id"],
        severity=req.severity,
        source="blended"
    )
    db.add(forecast)
    await db.flush()
    logger.info(f"Created ForecastRun {forecast.id} for occupation {result['occupation_id']}")

    # 2. Store the individual metrics
    metrics_to_save = [
        ForecastMetric(forecast_id=forecast.id, key="risk", value=blended_risk),
        ForecastMetric(forecast_id=forecast.id, key="wagePremium", value=baseline["wage_premium"]),
        ForecastMetric(forecast_id=forecast.id, key="employmentChange", value=baseline["employment_change"]),
    ]
    db.add_all(metrics_to_save);
    
    # The commit is handled by the dependency wrapper (get_db_session)
    # await db.commit()

    # Mock User Signal for demo purposes
    user_current_signal = (blended_risk / 100) * 0.85 # User signal 15% lower than global
    user_vs_global_delta = user_current_signal - (blended_risk / 100)

    # 3. Return the response model
    return ForecastResponse(
        risk=round(blended_risk, 2),
        wagePremium=baseline["wage_premium"],
        employmentChange=baseline["employment_change"],
        timeline=result["timeline"],
        sources=[str(baseline["source"])],
        confidence=confidence,
        user_current_signal=user_current_signal,
        user_vs_global_delta=user_vs_global_delta
    )
