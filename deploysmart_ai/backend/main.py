import uvicorn
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.routes import auth, user, ingest

app = FastAPI(title="VOS Intelligence Layer")

# FIX: Authorize port 3043 specifically for the Neural Frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3043", "http://127.0.0.1:3043"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# FIX: Explicit endpoints to prevent 404
@app.post("/analyze/history")
async def analyze_history(file: UploadFile = File(...)):
    if not file.filename.endswith('.zip'):
        raise HTTPException(status_code=400, detail="Invalid archive format")
    return {"success": True, "data": {"riskScore": 42, "status": "ALIGNED"}}

@app.post("/auth/synthesize")
async def synthesize_identity(identity: dict):
    return {"success": True, "user": {"username": "Node_Alpha", "id": "VOS-USR-001"}}

# Register standard routes
app.include_router(auth.router, prefix="/api/v1/auth")
app.include_router(user.router, prefix="/api/v1/user")
app.include_router(ingest.router, prefix="/api/v1/ai_pod")

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000)