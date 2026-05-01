from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ...db import get_db
from ...models.survey import CommunitySignal

router = APIRouter(prefix="/survey", tags=["survey"])

@router.post("/vibe-check")
async def vibe_check(payload: dict, db: Session = Depends(get_db)):
    try:
      signal = CommunitySignal(
          job_label=payload.get("jobLabel"),
          agreement_level=payload.get("agreementLevel"),
          step_key=payload.get("keyName"),
          metadata_json=payload
      )
      db.add(signal)
      db.commit()
      return {"status": "success"}
    except Exception as e:
      raise HTTPException(status_code=500, detail=str(e))