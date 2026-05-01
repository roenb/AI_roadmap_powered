from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Dict, Any, List
import logging
from ..services.readiness_engine import ReadinessEngine

router = APIRouter()
logger = logging.getLogger(__name__)

class ReadinessRequest(BaseModel):
    role: str
    infra: str = "Standard"
    aiExperience: str = "Novice"
    industry: str = "General"

class ReadinessResponse(BaseModel):
    status: str
    back_propagation_active: bool
    analysis: Dict[str, Any]

@router.post("/analyze", response_model=ReadinessResponse)
async def analyze_readiness(request: ReadinessRequest):
    try:
        prompt = ReadinessEngine.construct_roadmap_prompt({
            "currentRole": request.role,
            "infra": request.infra,
            "aiExperience": request.aiExperience,
            "industry": request.industry
        })
        is_active = ReadinessEngine.is_back_prop_active()
        logger.info(f"Readiness Analysis requested for {request.role}. BackProp: {is_active}")
        analysis_result = {
            "role": request.role,
            "displacement_risk": "High (92%)" if is_active else "Moderate (65%)", 
            "transformation_year": "2027" if is_active else "2030",
            "roadmap": [ "Phase 1: Digital Audit", "Phase 2: Agentic Integration", "Phase 3: Strategic Oversight" ],
            "magnification_notes": "Recursive error correction applied." if is_active else "Standard linear projection."
        }
        return { "status": "success", "back_propagation_active": is_active, "analysis": analysis_result }
    except Exception as e:
        logger.error(f"Readiness Analysis Failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))