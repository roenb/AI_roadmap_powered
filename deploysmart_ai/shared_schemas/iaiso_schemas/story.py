# shared_schemas/deploysmart_ai_schemas/story.py
# Shared Pydantic models for story/output-related schemas
# Generated based on usage in ai_pod/app/routes/story_generation.py

from pydantic import BaseModel
from typing import List, Dict, Any, Optional

class StoryInputData(BaseModel):
    # \"\"\"Placeholder for story input data (extend as needed).\"\"\"\"
    title: Optional[str] = None
    theme: Optional[str] = None
    length: Optional[str] = "medium"  # e.g., 'short', 'medium', 'long'
    tone: Optional[str] = "inspirational"  # e.g., 'inspirational', 'cautionary'

class StorytellingResponse(BaseModel):
    # \"\"\"Response model for generated story output.\"\"\"
    story_title: str
    story_content: str
    summary: Optional[str] = None
    key_themes: List[str] = []
    metadata: Dict[str, Any] = {}  # e.g., {'generated_at': timestamp, 'model': 'llama3.2'}
