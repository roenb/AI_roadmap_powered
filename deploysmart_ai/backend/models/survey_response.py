from sqlalchemy import ForeignKey, DateTime, String, UUID, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime
from uuid import uuid4
from ..database.base import Base


class SurveyResponse(Base):
    __tablename__ = "survey_responses"

    id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    occupation_id: Mapped[int] = mapped_column(ForeignKey("occupations.id"), index=True)
    period: Mapped[str] = mapped_column(String)  # "daily", "weekly", "monthly" (for time-locking)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="survey_responses")
    answers = relationship("SurveyAnswer", back_populates="response")
