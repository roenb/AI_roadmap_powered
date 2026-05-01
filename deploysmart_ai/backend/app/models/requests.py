from sqlalchemy import Column, Integer, String, DateTime, JSON
from datetime import datetime

# Assuming Base is defined in app.db.base
# from app.db.base import Base

class SkillPlanRequest(
    object
): # Replace object with Base once actual SQLAlchemy Base is available
    __tablename__ = "skill_plan_request"

    id = Column(Integer, primary_key=True)
    email = Column(String, nullable=False)
    occupation = Column(String, nullable=False)
    skills_json = Column(JSON, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class TeamRoadmapRequest(
    object
): # Replace object with Base once actual SQLAlchemy Base is available
    __tablename__ = "team_roadmap_request"

    id = Column(Integer, primary_key=True)
    email = Column(String, nullable=False)
    occupation = Column(String, nullable=False)
    company_name = Column(String)
    maturity_score = Column(Integer)
    forecast_json = Column(JSON, nullable=False)
    maturity_json = Column(JSON, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
