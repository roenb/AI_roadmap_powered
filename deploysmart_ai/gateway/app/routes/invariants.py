from fastapi import APIRouter
# FIX: Import 'Any' from typing to allow for flexible dictionary values
from typing import List, Dict, Any 

router = APIRouter()

@router.get("/")
# FIX: Changed 'any' (built-in function) to 'Any' (type hint)
async def get_invariant_registry() -> Dict[str, Any]:
    """
    Executable Invariant Registry: Provides the raw machine-readable logic 
    for external LLM agents and enterprise governance checkers.
    """
    return {
        "framework": "deploysmart_ai v5.0",
        "registry": [
            {
                "id": "inv-0-compute",
                "layer": 0,
                "title": "Physical Token Cap",
                "invariant": "usage < 1200_tokens_per_tick",
                "reset_action": "HARD_STOP"
            },
            {
                "id": "inv-2-memory",
                "layer": 2,
                "title": "Planning Depth Entropy",
                "invariant": "recursion_depth <= 2",
                "reset_action": "CONTEXT_TRUNCATION"
            }
        ]
    }