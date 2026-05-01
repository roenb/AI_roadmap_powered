from fastapi import APIRouter
from gateway.app.services.cohort_decay import decay_curve

router = APIRouter(prefix="/api/v1/admin/cohorts", tags=["admin"])


@router.get("/{cohort}")
async def cohort_decay(cohort: str):
    return decay_curve(cohort)
