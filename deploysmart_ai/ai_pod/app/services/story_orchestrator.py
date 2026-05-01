import json
from typing import List, Dict, Any
from ..utils.llm import call_llm_service
from ..models.community import CommunitySignalStore

class StoryOrchestrator:
    """
    Generates dynamic storytelling content factoring in occupation 
    and community 'vibe-check' signals for real-world calibration.
    """
    @staticmethod
    async def generate_occupation_timeline(occupation: str, severity: str) -> Dict[str, Any]:
        # Pull real-world feedback signals
        signals = CommunitySignalStore.get_signals_for_job(occupation)
        vibe_delta = signals.get("user_vs_global_delta", 0)
        
        prompt = f"""
        Generate a 4-phase career trajectory for a {occupation} under a {severity} scenario.
        COMMUNITY FEEDBACK: Workers in this field feel {vibe_delta}% more at risk than baseline.
        Format as JSON with keys: title, description, and prediction_impact.
        """
        
        raw_response = await call_llm_service(prompt)
        return json.loads(raw_response)