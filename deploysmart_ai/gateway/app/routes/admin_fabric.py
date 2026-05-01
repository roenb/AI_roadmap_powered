from fastapi import APIRouter
from gateway.app.fabric.executor import EXECUTION_LOGS

router = APIRouter(prefix="/api/v1/admin/fabric", tags=["admin"])


@router.get("/manifests")
async def manifests():
    return EXECUTION_LOGS
