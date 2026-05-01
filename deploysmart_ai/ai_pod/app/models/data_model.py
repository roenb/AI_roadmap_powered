from pydantic import BaseModel
import db  # Assume DB connection

class DataModel(BaseModel):
  value_proposition: str
  target_customer: str
  unique_differentiator: str
  revenue_model: str
  ai_use_case_suggestions: list
  kpis: list
  bmc: dict
  swot: dict
  lean_canvas: dict
  porters_five_forces: dict
  pestle: dict
  roadmap: dict

def save_to_db(output: DataModel):
  db.insert(output.dict())

def get_from_db(id: int):
  return db.get(id)
