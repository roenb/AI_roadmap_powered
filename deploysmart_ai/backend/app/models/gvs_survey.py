from sqlalchemy import Column, Integer, String, Boolean, DateTime, Numeric, JSON, ForeignKey, Date
from sqlalchemy.orm import relationship
from datetime import datetime

# Assuming Base is defined in app.db.base
# from app.db.base import Base

class SurveyRespondent(
    object
): # Replace object with Base once actual SQLAlchemy Base is available
    __tablename__ = "survey_respondent"
    id = Column(Integer, primary_key=True)
    email = Column(String)
    hashed_email = Column(String, unique=True)
    is_business_email = Column(Boolean, default=False)
    occupation = Column(String)
    department = Column(String)
    role_level = Column(String)
    country = Column(String)
    newsletter_opt_in = Column(Boolean, default=False)
    company_report_opt_in = Column(Boolean, default=False)
    crm_contact_id = Column(String)
    crm_sync_status = Column(String, default='pending')
    created_at = Column(DateTime, default=datetime.utcnow)


class OccupationSurveyResponse(
    object
): # Replace object with Base once actual SQLAlchemy Base is available
    __tablename__ = "occupation_survey_response"
    id = Column(Integer, primary_key=True)
    respondent_id = Column(Integer, ForeignKey("survey_respondent.id"))
    occupation = Column(String, nullable=False)
    survey_wave_label = Column(String)
    ai_usage_percent = Column(Integer)
    sentiment = Column(Integer)
    final_risk_percent = Column(Numeric(5,2))
    survey_payload = Column(JSON, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class OccupationForecastSnapshot(
    object
): # Replace object with Base once actual SQLAlchemy Base is available
    __tablename__ = "occupation_forecast_snapshot"
    id = Column(Integer, primary_key=True)
    occupation = Column(String, nullable=False, index=True)
    time_bucket = Column(Date, nullable=False)
    avg_ai_usage = Column(Numeric(5,2))
    avg_risk = Column(Numeric(5,2))
    severity_level = Column(String)
    trend_direction = Column(String)
    chart_payload = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)


class NewsletterSubscriber(
    object
): # Replace object with Base once actual SQLAlchemy Base is available
    __tablename__ = "newsletter_subscriber"
    id = Column(Integer, primary_key=True)
    email = Column(String, unique=True, nullable=False)
    occupation = Column(String)
    is_business_email = Column(Boolean, default=False)
    weekly_digest_enabled = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class CompanyReadinessLead(
    object
): # Replace object with Base once actual SQLAlchemy Base is available
    __tablename__ = "company_readiness_lead"
    id = Column(Integer, primary_key=True)
    email = Column(String, nullable=False)
    company_name = Column(String)
    intent_level = Column(String, default='curious')
    crm_lead_id = Column(String)
    crm_sync_status = Column(String, default='pending')
    created_at = Column(DateTime, default=datetime.utcnow)
