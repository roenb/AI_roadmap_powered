from sqlmodel import Field, SQLModel
from typing import Optional
from datetime import datetime

# --- GVS Interaction Log (Lead Sink) ---
class GvsInteractionLog(SQLModel, table=True):
    """Table to store anonymous public survey interactions for later analysis/CRM sync."""
    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)
    
    # Core Data
    occupation: str = Field(index=True)
    risk_model: str
    country: Optional[str] = Field(default=None, index=True)
    
    # Calculated Result
    final_risk_percent: Optional[float] = Field(default=None)
    
    # Lead Data
    email: Optional[str] = Field(default=None, index=True)
    opt_in_lead: bool = Field(default=False)
    opt_in_newsletter: bool = Field(default=False)
    
    # Technical Context
    user_agent: Optional[str] = None
    ip_address: Optional[str] = None
    input_data_json: str # Store JSON string of raw user input (FE selections)
    survey_results_json: Optional[str] = None # Store JSON string of survey answers
    
    # Status
    crm_synced: bool = Field(default=False)
    
    # NEW: Link to logged-in user
    user_id: Optional[str] = Field(default=None, index=True) # Used to link history

# --- A/B Test Log (Growth Sink) ---
class AbTestLog(SQLModel, table=True):
    """Table to store anonymous A/B test interactions for growth analytics."""
    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)
    
    test_id: str = Field(index=True)
    variant: str = Field(index=True)
    action: str = Field(index=True) # e.g. 'view', 'click', 'conversion'
    
    # Context
    session_id: Optional[str] = Field(default=None, index=True) # Anonymous session key
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
