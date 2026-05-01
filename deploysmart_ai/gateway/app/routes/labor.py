import logging
from fastapi import APIRouter, HTTPException
from typing import Dict, List

router = APIRouter()
logger = logging.getLogger(__name__)

@router.get("/pressure-manifest")
async def get_pressure_manifest():
    """
    Returns the live Pressure-Control metrics mapped to framework invariants.
    Used for both UI visualization and LLM system-prompt ingestion.
    """
    return {
        "framework": "deploysmart_ai v5.0",
        "global_stats": {
            "market_mass": "$757B",
            "roi_coefficient": 3.7,
            "adoption_friction": 0.78
        },
        "active_invariants": [
            {"id": "inv-0", "status": "enforced", "desc": "Max tokens per 5s window = 1000"},
            {"id": "inv-3.5", "status": "monitoring", "desc": "Regime shift detection threshold = 0.82"}
        ]
    }
