from fastapi import APIRouter
from typing import List, Dict
import logging

router = APIRouter(prefix="/forecast", tags=["forecast"])
logger = logging.getLogger(__name__)

# --- EXPANDED MASTER OCCUPATION LIST (White Collar & Entrepreneurial) ---
# This list drives the viral EntryLightbox and GVS signaling engine.
OCCUPATIONS = [
    {"id": "entrepreneur", "name": "Entrepreneur / Founder"},
    {"id": "exec_lead", "name": "Executive Leadership (C-Suite)"},
    {"id": "soft_dev", "name": "Software Developer (Full Stack)"},
    {"id": "data_sci", "name": "Data Scientist / ML Engineer"},
    {"id": "proj_mgr", "name": "Technical Project Manager"},
    {"id": "mkt_mgr", "name": "Growth Marketing Manager"},
    {"id": "fin_analyst", "name": "Financial Analyst (Investment/Corp)"},
    {"id": "hr_lead", "name": "Strategic HR / People Ops"},
    {"id": "lawyer", "name": "Legal Counsel / Attorney"},
    {"id": "accountant", "name": "Chartered Accountant / Auditor"},
    {"id": "ux_ui", "name": "Product / UX-UI Designer"},
    {"id": "cyber_sec", "name": "Cybersecurity Architect"},
    {"id": "consultant", "name": "Management Consultant"},
    {"id": "sales_exec", "name": "Enterprise Sales Executive"},
    {"id": "ops_coord", "name": "Supply Chain / Ops Coordinator"},
    {"id": "content_strat", "name": "Content Strategist / Editor"},
    {"id": "junior_dev", "name": "Junior Software Engineer"},
    {"id": "mlops_eng", "name": "MLOps / AI Infrastructure Eng"},
    {"id": "prompt_eng", "name": "Prompt Engineer / AI Specialist"},
    {"id": "ai_ethicist", "name": "AI Ethics & Governance Officer"},
    {"id": "workflow_arch", "name": "Agentic Workflow Architect"},
    {"id": "nurse", "name": "Diagnostics Support Nurse"},
    {"id": "teacher", "name": "Education Admin / Teacher"},
    {"id": "paralegal", "name": "Corporate Paralegal"},
    {"id": "travel_coord", "name": "Executive Travel Coordinator"}
]

@router.get("/occupations", response_model=List[Dict[str, str]])
async def get_occupations():
    """
    Phase 1: Acquisition - Returns the full white-collar occupation manifold.
    Supports multilingual search and typing in the EntryLightbox.
    """
    logger.info("Gateway: Fetching expanded occupation manifold")
    return OCCUPATIONS
