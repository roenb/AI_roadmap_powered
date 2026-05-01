from sqlalchemy import ForeignKey, String, Float, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from uuid import uuid4
from ..database.base import Base


class SurveyAnswer(Base):
    __tablename__ = "survey_answers"

    id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    survey_id: Mapped[UUID] = mapped_column(ForeignKey("survey_responses.id"), index=True)
    question_key: Mapped[str] = mapped_column(String)
    numeric_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    text_value: Mapped[str | None] = mapped_column(String, nullable=True)
    
    # Relationships
    response = relationship("SurveyResponse", back_populates="answers")
