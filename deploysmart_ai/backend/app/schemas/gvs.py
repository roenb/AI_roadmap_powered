from pydantic import BaseModel, EmailStr
from typing import Optional, Dict, Any

class GvsInteraction(BaseModel):
    """Schema for the anonymous public survey interaction.
    This captures the user's selected context for later analysis/CRM sync.
    """
    occupation: str
    risk_model: str
    country: Optional[str] = None
    email: Optional[EmailStr] = None # Optional lead capture
    opt_in_lead: bool = False
    opt_in_newsletter: bool = False
    
    # Context data for the backend to calculate the result
    input_data_json: Dict[str, Any] # Raw data selected by the user in the FE
    survey_results: Optional[Dict[str, Any]] = None 
    
    # NEW: Optional session and user ID for history/AB testing tie-in
    session_key: Optional[str] = None
    user_id: Optional[str] = None 
    
class GvsForecastRequest(BaseModel):
    """Schema for requesting base forecast data (if needed)."""
    occupation: str
    risk_model: str

class AbTestLogEntry(BaseModel):
    """Schema for logging A/B test events (views, clicks)."""
    test_id: str
    variant: str
    action: str
    session_key: Optional[str] = None
