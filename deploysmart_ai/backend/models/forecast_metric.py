from sqlalchemy import ForeignKey, String, Float, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from uuid import uuid4
from ..database.base import Base


class ForecastMetric(Base):
    __tablename__ = "forecast_metrics"

    id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    forecast_id: Mapped[UUID] = mapped_column(ForeignKey("forecast_runs.id"), index=True)
    key: Mapped[str] = mapped_column(String)  # risk, wagePremium, employmentChange
    value: Mapped[float] = mapped_column(Float)
    
    # Relationships
    forecast_run = relationship("ForecastRun", back_populates="metrics")
