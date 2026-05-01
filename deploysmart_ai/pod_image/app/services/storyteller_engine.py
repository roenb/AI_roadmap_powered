import random
import os

# "Integrate the back propagation as a default on"
BACK_PROP_ENABLED = os.getenv("BACK_PROPAGATION_ENABLED", "true").lower() == "true"

class StorytellerEngine:
    """
    The internal logic of the Pod. 
    Generates the 'Career Forecast' narrative based on user vectors.
    """
    
    @staticmethod
    def generate_forecast(user_role: str, tier: str) -> dict:
        # 1. Base Analysis
        risk_score = random.randint(35, 85) # Mocking the vector math
        
        base_narrative = (
            f"As a {user_role}, your workflow vectors intersect significantly with "
            f"Generative Agent capabilities expected in Q3 2026."
        )

        # 2. Back Propagation Magnification (The 'Smart' Layer)
        insight = "Standard analysis complete."
        if BACK_PROP_ENABLED:
            # Simulate the recursive refinement loop
            insight = StorytellerEngine._apply_back_propagation(user_role, risk_score)

        return {
            "role": user_role,
            "risk_score": risk_score,
            "narrative": base_narrative,
            "magnified_insight": insight,
            "tier_context": tier
        }

    @staticmethod
    def _apply_back_propagation(role: str, score: int) -> str:
        """
        Refines the insight by looking 'backwards' from the future state.
        """
        strategies = [
            "Focus on 'Human-in-the-Loop' supervision protocols.",
            "Shift from 'Creation' to 'Orchestration' of outputs.",
            "Develop proprietary evaluation metrics for agentic work."
        ]
        strategy = random.choice(strategies)
        
        return (
            f"[MAGNIFIED ANALYSIS] Back-propagating from 2027 outcomes reveals a critical path: "
            f"{strategy} This reduces your displacement risk from {score}% to {int(score * 0.6)}%."
        )
