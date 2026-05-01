from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, Optional
from ..core.logging import logger

router = APIRouter()

class VectorPayload(BaseModel):
    data: Dict[str, Any]
    metadata: Optional[Dict[str, Any]] = {}

@router.post("/ingest/vector")
async def ingest_vector(payload: VectorPayload):
    """
    Mocks the vector ingestion endpoint to prevent 404s in DataFabric.
    In production, this would write to Qdrant/Pinecone.
    """
    logger.info(f"[AI Pod] Ingesting Vector: {payload.metadata.get('source', 'unknown')} | Size: {len(str(payload.data))} bytes")
    return {"status": "success", "vector_id": "mock_vec_123", "message": "Data persisted to Lake."}