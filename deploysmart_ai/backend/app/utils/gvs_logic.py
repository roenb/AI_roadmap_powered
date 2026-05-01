from typing import Dict, Any, Optional

def calculate_final_risk(raw_input: Dict[str, Any], survey_results: Optional[Dict[str, Any]]) -> float:
    """Calculates the final personalized AI displacement risk percentage (SSOT).
    
    This logic mirrors the calculation performed in the frontend (OccupationForecastDashboard.jsx)
    to ensure the backend validates and logs the correct final score.
    """
    # Data extracted from FE's rawInputData
    initial_headcount = raw_input.get('initialHeadcount')
    final_headcount = raw_input.get('finalHeadcount') # Headcount after model erosion, before personal adjustment
    personal_adjustment = raw_input.get('personalRiskAdjustment', 0.0)

    if not initial_headcount or not final_headcount or initial_headcount == 0:
        return 0.0 # Return 0 if data is incomplete

    # 1. Calculate the model's base risk percentage (e.g., -45% for medium model)
    model_change_percent = ((final_headcount - initial_headcount) / initial_headcount) * 100
    
    # 2. Apply the personal adjustment (e.g., +5.2% from the survey)
    final_risk = model_change_percent + personal_adjustment
    
    return round(final_risk, 2)
