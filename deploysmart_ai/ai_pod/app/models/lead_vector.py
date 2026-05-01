from sqlalchemy import Column, Integer, String, Float, JSON, DateTime, Boolean
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()

class LeadVector(Base):
    __tablename__ = "lead_vectors"

    # IDENTITY (The "Shadow Profile" Strategy)
    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(String, unique=True, index=True, nullable=False) # The Cookie/Local ID
    email = Column(String, nullable=True, index=True) # Null until conversion
    
    # THE PHYSICS STATE (Calculated by EntropyService)
    current_role = Column(String)
    industry_sector = Column(String)
    
    # The Core 3 Variables
    entropy_score = Column(Float)  # 0-100 (Chaos/Humanity)
    gravity_score = Column(Float)  # 0-100 (AI Pressure)
    friction_score = Column(Float) # 0-100 (Regulatory Drag)
    
    displacement_velocity = Column(Float) # The final output
    
    # RAW DATA STORAGE (For "Next Level Access")
    raw_skills = Column(JSON) # List of strings
    raw_history = Column(JSON) # Full job history dump
    
    # PIPELINE STATUS
    crm_synced = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)