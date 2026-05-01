from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, JSON
from ..database import Base

class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(Integer, primary_key=True)
    user_id = Column(String, nullable=True)
    email = Column(String)
    action = Column(String)
    ip_address = Column(String)
    user_agent = Column(String)
    metadata = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)
