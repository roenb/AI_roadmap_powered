import os
from sqlalchemy.orm import Session
from ..models import User, SubscriptionTier

# --- CONFIGURATION ---
# "Integrate the back propagation as a default on with a setting for off in the l.env"
BACK_PROP_ENABLED = os.getenv("BACK_PROPAGATION_ENABLED", "true").lower() == "true"

class ResourceGovernor:
    """
    Enforces the 'Thin Margin' between compute power and AI features.
    Prevents escalation of privileges.
    """
    TIER_LIMITS = {
        SubscriptionTier.BASE: 10.0,
        SubscriptionTier.PREMIUM: 100.0,
        SubscriptionTier.ENTERPRISE: 1000.0
    }

    @staticmethod
    def check_access(user: User, required_cost: float) -> bool:
        # 1. Check Hard Quota
        if user.compute_credits_used + required_cost > user.max_compute_limit:
            return False
            
        # 2. Check Tier Access for Advanced Features (Back Prop)
        if required_cost > 5.0 and user.subscription_tier == SubscriptionTier.BASE:
            return False # Prevent privilege escalation
            
        return True

    @staticmethod
    def consume_credits(db: Session, user: User, cost: float):
        user.compute_credits_used += cost
        db.commit()

class AGIEngine:
    """
    The core intelligence engine. Handles 'Magnification' via Back Propagation.
    """
    @staticmethod
    def generate_insight(db: Session, user: User, context_data: dict) -> str:
        cost = 2.0 if not BACK_PROP_ENABLED else 8.0 # Higher cost for magnified logic
        
        # Security Check
        if not ResourceGovernor.check_access(user, cost):
            return "INSIGHT REDACTED: Upgrade to Premium for Deep Analysis."

        # Core Logic
        insight = "Standard analysis applied."
        
        if BACK_PROP_ENABLED:
            # "Highest quality AGI possible magnification"
            insight = AGIEngine._apply_back_propagation_magnification(context_data)
            
        ResourceGovernor.consume_credits(db, user, cost)
        return insight

    @staticmethod
    def _apply_back_propagation_magnification(data: dict) -> str:
        """
        Simulates the recursive quality assessment logic.
        In a real scenario, this would loop through the model output to refine it.
        """
        # Placeholder for the complex logic requested
        return f"MAGNIFIED INSIGHT: Based on recursive analysis of {len(data)} vectors, the optimal path is divergence."
