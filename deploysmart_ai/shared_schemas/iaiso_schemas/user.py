# shared_schemas/deploysmart_ai_schemas/user.py
# Shared Pydantic models for user/gateway-related schemas
# Generated based on usage in ai_pod/app/routes/story_generation.py

from pydantic import BaseModel, UUID4
from typing import Optional, Dict, Any

class StoryGenerationContext(BaseModel):
    # \"\"\"Input context from gateway for story generation.\"\"\"
    user_id: UUID4
    occupation: str
    severity_law: str  # e.g., 'high', 'medium', 'low'
    timeline_step_year: int  # e.g., 2026
    previous_survey_signals: Optional[Dict[str, Any]] = None  # Survey data dict
    raw_data_points: Optional[Dict[str, Any]] = None  # Raw input data
