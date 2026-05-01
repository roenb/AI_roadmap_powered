from pydantic import BaseModel, Field
from typing import Dict, Optional
from datetime import datetime

class Persona(BaseModel):
    user_id: Optional[str] = Field(default=None)
    occupation: str
    survey_responses: Dict[str, object] = Field(default_factory=dict)
    forecast_narrative: Optional[str] = None
    trust_level: str = Field(default="anonymous")
    last_updated: datetime = Field(default_factory=datetime.utcnow)