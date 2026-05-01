from sqlalchemy.orm import Session
from ..models import User, ActionItem, Skill, SubscriptionTier
from datetime import datetime, timedelta
import json

def ingest_linkedin_profile(db: Session, user: User, full_profile_data: dict):
    """
    Parses full LinkedIn JSON and populates Skills and History.
    """
    # 1. Update Basic Info
    if 'headline' in full_profile_data:
        user.current_role = full_profile_data['headline']
    if 'location' in full_profile_data:
        user.location = full_profile_data['location'].get('name')
        
    # 2. Extract Skills (Mock parsing logic)
    # In a real scraper, this comes from the 'skills' section of the JSON
    incoming_skills = full_profile_data.get('skills', [])
    
    # Clear old skills to avoid duplicates on re-sync (simplified strategy)
    db.query(Skill).filter(Skill.user_id == user.id).delete()
    
    for skill_name in incoming_skills:
        new_skill = Skill(user_id=user.id, name=skill_name, proficiency="Verified")
        db.add(new_skill)
        
    db.commit()
    generate_weekly_plan(db, user)

def generate_weekly_plan(db: Session, user: User):
    """
    The 'Brain' of the SaaS. Generates Action Items based on Tier and Role.
    """
    # Clear pending generic items
    db.query(ActionItem).filter(ActionItem.user_id == user.id, ActionItem.status == 'pending').delete()
    
    items = []
    
    # --- TIER 1: BASE USER (Newsletter / Generic) ---
    if user.subscription_tier == SubscriptionTier.BASE:
        items.append(ActionItem(
            user_id=user.id,
            title=f"Weekly Forecast: {user.industry} Update",
            description="Read your generated newsletter about AI impacts in your sector.",
            category="Reading",
            priority="high"
        ))
        items.append(ActionItem(
            user_id=user.id,
            title="Update Employment Data",
            description="Keep your profile current to ensure accurate forecasting.",
            category="Admin",
            priority="low"
        ))
        
    # --- TIER 2: PREMIUM USER (Active Coaching) ---
    elif user.subscription_tier == SubscriptionTier.PREMIUM:
        # Mock Logic: Real logic would use LLM analysis of User.skills vs Market Trends
        items.append(ActionItem(
            user_id=user.id,
            title="Skill Gap Analysis",
            description=f"Your role as {user.current_role} has a 40% drift detected. Start a course on 'Agentic Workflows'.",
            category="Upskill",
            priority="critical"
        ))
        items.append(ActionItem(
            user_id=user.id,
            title="LinkedIn Network Action",
            description="Connect with 3 leaders in 'Generative Engineering' to diversify your graph.",
            category="Networking",
            priority="medium"
        ))
        items.append(ActionItem(
            user_id=user.id,
            title="Weekly Pulse Survey",
            description="Take the 2-minute survey to refine your automation risk score.",
            category="Survey",
            priority="high"
        ))
        
    db.add_all(items)
    db.commit()