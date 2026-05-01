# deploysmart_ai_web_src/ai_pod/app/schemas/story_output.py
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any

class StoryInputData(BaseModel):
    title: Optional[str] = None
    theme: Optional[str] = "systemic_sovereignty"
    length: Optional[str] = "medium"
    tone: Optional[str] = "analytical"
    # INTEGRATED: Allow targeting specific framework layers for the blog audit
    target_layer: Optional[str] = Field(None, pattern="^L[0-6]$") 

class StorytellingResponse(BaseModel):
    story_title: str
    story_content: str
    summary: Optional[str] = None
    key_themes: List[str] = []
    
    # CRITICAL INTEGRATION: Invariant Audit Results
    # Matches the 'L6 Breach' logic in your blog [slug].tsx
    invariants_checked: List[str] = []
    backprop_magnification_factor: float = 1.0
    
    # Metadata for SEO and Registry
    metadata: Dict[str, Any] = {
        "framework_version": "deploysmart_ai-1.0",
        "mechanical_status": "aligned"
    }