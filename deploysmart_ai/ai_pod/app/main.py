from fastapi import FastAPI, Depends, HTTPException, Request, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
from sqlalchemy.orm import Session
from .database import engine, Base, get_db
from .services import linkedin_service, coaching_service, ingestion_service, crm_service, agi_engine, readiness_engine
from .models import User, ActionItem, SubscriptionTier
import os

Base.metadata.create_all(bind=engine)

app = FastAPI(title="DeploySmart AI Backend", version="6.0")

origins = [
    "http://localhost:3043",
    "http://localhost:3000",
    os.getenv("FRONTEND_URL", "")
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Schemas ---
class LinkedInAuthRequest(BaseModel):
    code: str
    redirect_uri: str

class UserProfileSync(BaseModel):
    user_id: int
    headline: str
    location: Optional[str] = None
    skills: List[str] = []
    summary: Optional[str] = None

class ActionItemResponse(BaseModel):
    id: int
    title: str
    description: str
    category: str
    priority: str

class UserResponse(BaseModel):
    id: int
    email: str
    first_name: str
    tier: str
    role: str | None
    company_name: str | None
    is_corporate_lead: bool

class ReadinessResponse(BaseModel):
    score: int
    verdict: str
    missing_critical_skills: List[str]
    analysis: str

# --- Routes ---
@app.get("/")
def read_root():
    return {"status": "active", "service": "DeploySmart AI Core"}

@app.post("/api/v1/auth/linkedin", response_model=UserResponse)
async def linkedin_auth(auth_req: LinkedInAuthRequest, request: Request, db: Session = Depends(get_db)):
    try:
        token = await linkedin_service.exchange_code_for_token(auth_req.code, auth_req.redirect_uri)
        profile_data = await linkedin_service.get_linkedin_profile(token)
        user = linkedin_service.get_or_create_user(db, profile_data)
        
        if user.email:
            ingestion_service.process_corporate_lead(db, user, user.email)
            if user.is_corporate_lead:
                crm_service.trigger_pipeline(db, user, "user_signup_corporate")
            else:
                crm_service.trigger_pipeline(db, user, "user_signup_base")
            
        client_host = request.client.host
        user.location = "Detected-" + client_host 
        db.commit()

        return {
            "id": user.id,
            "email": user.email,
            "first_name": user.first_name,
            "tier": user.subscription_tier,
            "role": user.current_role,
            "company_name": user.company.name if user.company else None,
            "is_corporate_lead": user.is_corporate_lead
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/v1/user/upload_resume")
async def upload_resume(user_id: int = Form(...), file: UploadFile = File(...), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user: raise HTTPException(status_code=404)
    try:
        content = await file.read()
        text_content = str(content) 
        ingestion_service.process_resume_upload(db, user, text_content)
        crm_service.trigger_pipeline(db, user, "premium_feature_use", context={"source": "resume_upload"})
        coaching_service.generate_weekly_plan(db, user)
        return {"status": "success"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/coach/dashboard/{user_id}", response_model=List[ActionItemResponse])
def get_dashboard(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user: raise HTTPException(status_code=404)
    
    # Trigger AGI if Premium
    if user.subscription_tier == SubscriptionTier.PREMIUM:
        agi_engine.AGIEngine.generate_insight(db, user, {"role": user.current_role})

    items = db.query(ActionItem).filter(ActionItem.user_id == user_id, ActionItem.status != 'completed').all()
    return [{"id": i.id, "title": i.title, "description": i.description, "category": i.category, "priority": i.priority} for i in items]

@app.get("/api/v1/coach/readiness/{user_id}", response_model=ReadinessResponse)
def get_readiness_analysis(user_id: int, db: Session = Depends(get_db)):
    """ The Upsell Calculation Endpoint """
    user = db.query(User).filter(User.id == user_id).first()
    if not user: raise HTTPException(status_code=404)
    
    # Gated Logic: In a real app, you might blur this data if not Paid
    # For now, we calculate it to show the 'Preview'
    analysis = readiness_engine.ReadinessEngine.calculate_score(user)
    return analysis