from sqlalchemy import String, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship
from ..database.base import Base


class Occupation(Base):
    __tablename__ = "occupations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String, unique=True, index=True)
    category: Mapped[str] = mapped_column(String)
    
    # Relationships
    tasks = relationship("Task", back_populates="occupation")
    industry_data = relationship("IndustryData", back_populates="occupation")
    forecast_runs = relationship("ForecastRun", back_populates="occupation")
