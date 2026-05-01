from sqlalchemy import String, Float, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship
from ..database.base import Base


class IndustryData(Base):
    __tablename__ = "industry_data"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    occupation_id: Mapped[int] = mapped_column(ForeignKey("occupations.id"), index=True)
    year: Mapped[int] = mapped_column(Integer)
    automation_risk: Mapped[float] = mapped_column(Float)
    wage_premium: Mapped[float] = mapped_column(Float)
    employment_change: Mapped[float] = mapped_column(Float)
    source: Mapped[str] = mapped_column(String)  # OECD, WEF, McKinsey, BLS
    
    # Relationships
    occupation = relationship("Occupation", back_populates="industry_data")
