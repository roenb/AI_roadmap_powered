from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey, Text, Float
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from .database import Base
import enum

class SubscriptionTier(str, enum.Enum):
    BASE = "base"         
    PREMIUM = "premium"   
    ENTERPRISE = "enterprise"

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True)
    linkedin_id = Column(String, unique=True, index=True)
    
    # Profile Data
    first_name = Column(String, nullable=True)
    last_name = Column(String, nullable=True)
    profile_picture = Column(String, nullable=True)
    
    # Professional Vector
    current_role = Column(String, nullable=True)
    industry = Column(String, nullable=True)
    location = Column(String, nullable=True)
    country_code = Column(String, nullable=True)
    
    # System State
    subscription_tier = Column(String, default=SubscriptionTier.BASE)
    is_active = Column(Boolean, default=True)
    
    # SUBSCRIPTION FLAGS (Privacy/Compliance)
    newsletter_opt_in = Column(Boolean, default=True)
    marketing_opt_in = Column(Boolean, default=False)
    is_unsubscribed_all = Column(Boolean, default=False)

    last_login = Column(DateTime(timezone=True), onupdate=func.now())
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Governance
    compute_credits_used = Column(Float, default=0.0)
    max_compute_limit = Column(Float, default=10.0)

    # B2B
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=True)
    is_corporate_lead = Column(Boolean, default=False)

    # Relationships
    skills = relationship("Skill", back_populates="user", cascade="all, delete-orphan")
    work_history = relationship("WorkHistory", back_populates="user", cascade="all, delete-orphan")
    survey_responses = relationship("SurveyResponse", back_populates="user")
    action_plan = relationship("ActionItem", back_populates="user", cascade="all, delete-orphan")
    company = relationship("Company", back_populates="employees")

    def __repr__(self):
        return f"<User(email={self.email}, tier={self.subscription_tier})>"

# ... (Rest of models: Company, Skill, WorkHistory, SurveyResponse, ActionItem remain unchanged) ...
class Company(Base):
    __tablename__ = "companies"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True)
    domain = Column(String, index=True)
    industry = Column(String, nullable=True)
    lead_score = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    employees = relationship("User", back_populates="company")

class Skill(Base):
    __tablename__ = "user_skills"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    name = Column(String, index=True)
    proficiency = Column(String, default="Intermediate") 
    is_verified = Column(Boolean, default=False) 
    source = Column(String, default="linkedin")
    user = relationship("User", back_populates="skills")

class WorkHistory(Base):
    __tablename__ = "user_work_history"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    company = Column(String)
    role = Column(String)
    start_date = Column(String)
    end_date = Column(String, nullable=True)
    description = Column(Text, nullable=True)
    user = relationship("User", back_populates="work_history")

class SurveyResponse(Base):
    __tablename__ = "survey_responses"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    survey_type = Column(String) 
    data_payload = Column(Text) 
    submitted_at = Column(DateTime(timezone=True), server_default=func.now())
    user = relationship("User", back_populates="survey_responses")

class ActionItem(Base):
    __tablename__ = "user_action_items"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    title = Column(String)
    description = Column(Text)
    category = Column(String) 
    status = Column(String, default="pending") 
    priority = Column(String, default="medium")
    due_date = Column(DateTime(timezone=True), nullable=True)
    user = relationship("User", back_populates="action_plan")