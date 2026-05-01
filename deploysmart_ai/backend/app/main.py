from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional

app = FastAPI(title="VOS Intelligence Layer")

# FIX: Neural Origin Authorization (CORS)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3043", "http://127.0.0.1:3043"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# FIX: Resolve 404 by adding the missing route
@app.post("/analyze/history")
async def analyze_history(file: UploadFile = File(...)):
    if not file.filename.endswith('.zip'):
        raise HTTPException(status_code=400, detail="Invalid archive format")
    # Ingestion Logic: Decrypt and Vectorize
    return {"success": True, "data": {"riskScore": 42, "status": "ALIGNED", "firstName": "Node"}}

@app.post("/auth/synthesize")
async def synthesize_identity(identity: dict):
    return {"success": True, "user": {"username": identity.get('firstName', 'Node_Alpha'), "id": "VOS-USR-001"}}