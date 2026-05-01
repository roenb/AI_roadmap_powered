from sqlalchemy import ForeignKey, String, DateTime, UUID, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime
from uuid import uuid4
from ..database.base import Base


class ForecastRun(Base):
    __tablename__ = "forecast_runs"

    id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    occupation_id: Mapped[int] = mapped_column(ForeignKey("occupations.id"), index=True)
    severity: Mapped[str] = mapped_column(String)  # conservative | baseline | powerLaw
    source: Mapped[str] = mapped_column(String)    # static | survey | blended
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    
    # Relationships
    occupation = relationship("Occupation", back_populates="forecast_runs")
    metrics = relationship("ForecastMetric", back_populates="forecast_run")
