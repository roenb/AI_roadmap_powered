from sqlalchemy import ForeignKey, String, Float, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship
from ..database.base import Base


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    occupation_id: Mapped[int] = mapped_column(ForeignKey("occupations.id"), index=True)
    name: Mapped[str] = mapped_column(String)
    automation_risk: Mapped[float] = mapped_column(Float)  # 0–1

    # Relationships
    occupation = relationship("Occupation", back_populates="tasks")
