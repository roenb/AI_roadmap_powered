from sqlalchemy.orm import Session
from ..models import User, Skill, SubscriptionTier
import random

class ReadinessEngine:
    """
    The Core Paid Product. Calculates 'AI Readiness' based on Skill Vectors.
    This is the math behind the Upsell.
    """
    
    # Mock Knowledge Graph of 'Future-Proof' Skills
    FUTURE_PROOF_SKILLS = [
        "Strategic Thinking", "Ethics", "System Design", 
        "AI Orchestration", "Prompt Engineering", "Emotional Intelligence",
        "Complex Problem Solving", "Leadership"
    ]

    @staticmethod
    def calculate_score(user: User) -> dict:
        """
        Returns a 0-100 Score and a Gap Analysis.
        """
        user_skills = [s.name.lower() for s in user.skills]
        
        # 1. Calculate Match Ratio
        matches = 0
        missing = []
        
        for safe_skill in ReadinessEngine.FUTURE_PROOF_SKILLS:
            is_found = False
            for us in user_skills:
                if safe_skill.lower() in us:
                    matches += 1
                    is_found = True
                    break
            if not is_found:
                missing.append(safe_skill)
                
        # Base calculation (weighted by profile completeness)
        base_score = (matches / len(ReadinessEngine.FUTURE_PROOF_SKILLS)) * 100
        
        # Adjust for Industry Risk (Mock Logic)
        high_risk_industries = ["Manufacturing", "Data Entry", "Translation", "Finance"]
        risk_factor = 0.8 if user.industry in high_risk_industries else 1.0
        
        final_score = int(base_score * risk_factor)
        
        # Generate 'Coach' Verdict
        verdict = "CRITICAL" if final_score < 40 else "MODERATE" if final_score < 70 else "OPTIMIZED"
        
        return {
            "score": final_score,
            "verdict": verdict,
            "missing_critical_skills": missing[:3], # Top 3 gaps
            "analysis": f"Your role in {user.industry} shows {len(missing)} critical gaps against the 2026 Agentic Baseline."
        }