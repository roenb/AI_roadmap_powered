import math
from typing import List, Dict

# [SYSTEM] PROPRIETARY PHYSICS ENGINE
# Backend logic for calculating Role Displacement Velocity.
# This is where we would inject NLP models (BERT/RoBERTa) in the future.

class EntropyService:
    
    # Weighted Dictionaries for Heuristic Scoring
    HIGH_ENTROPY_TOKENS = {
        'strategy': 15, 'leadership': 12, 'negotiation': 10, 'empathy': 10,
        'architecture': 8, 'creative': 8, 'complex': 5, 'crisis': 15
    }
    
    HIGH_GRAVITY_TOKENS = {
        'data_entry': 20, 'reporting': 15, 'scheduling': 12, 'syntax': 10,
        'formatting': 10, 'calculation': 8, 'copywriting': 8, 'transcription': 15
    }
    
    REGULATORY_FRICTION = {
        'healthcare': 40, 'legal': 35, 'defense': 50, 'finance_compliance': 30
    }

    @staticmethod
    def calculate_state(role: str, industry: str, skills: List[str]) -> Dict[str, float]:
        # 1. BASELINE
        entropy = 50.0
        gravity = 50.0
        friction = 20.0

        # 2. SKILL VECTOR ANALYSIS
        # In a real ML model, we would use vector embeddings here.
        # For now, we use weighted token matching.
        
        normalized_skills = [s.lower() for s in skills]
        
        for skill in normalized_skills:
            # Check Entropy (Does this skill require a human?)
            for token, weight in EntropyService.HIGH_ENTROPY_TOKENS.items():
                if token in skill: entropy += weight
            
            # Check Gravity (Can an LLM do this?)
            for token, weight in EntropyService.HIGH_GRAVITY_TOKENS.items():
                if token in skill: gravity += weight

        # 3. INDUSTRY FRICTION MODIFIER
        # Some industries resist AI via law, not capability.
        ind_lower = industry.lower()
        for sector, drag in EntropyService.REGULATORY_FRICTION.items():
            if sector in ind_lower: friction = drag

        # 4. CLAMP VALUES
        entropy = min(95, max(10, entropy))
        gravity = min(95, max(10, gravity))
        friction = min(90, max(10, friction))

        # 5. VELOCITY FORMULA
        # V = (G - F) / E
        # High Gravity + Low Friction / Low Entropy = High Displacement Speed
        velocity_raw = (gravity - (friction * 0.6)) / (entropy * 0.08)
        velocity = min(100, max(0, velocity_raw * 10)) # Scale to 0-100

        return {
            "entropy": round(entropy, 1),
            "gravity": round(gravity, 1),
            "friction": round(friction, 1),
            "velocity": round(velocity, 1)
        }