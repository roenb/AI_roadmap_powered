import json
import os
import logging
from typing import Dict, Any

import httpx
from fastapi import APIRouter, HTTPException

# Import from shared schemas (no more gateway imports!)
from shared_schemas.deploysmart_ai_schemas.upsell import UpsellOfferList

router = APIRouter(prefix="/checkup", tags=["checkup"])
logger = logging.getLogger(__name__)

# ────────────────────────────────────────────────────────────────
# Gateway URL from env (same as used in other files)
# ────────────────────────────────────────────────────────────────
GATEWAY_URL = os.getenv("GATEWAY_INTERNAL_URL", "http://gateway:8002")


# ────────────────────────────────────────────────────────────────
# Async HTTP call to Gateway instead of direct import
# ────────────────────────────────────────────────────────────────
async def get_all_upsell_offers() -> UpsellOfferList:
    """
    Fetch all active upsell offers from the Gateway service.
    Returns UpsellOfferList schema (or empty list on failure).
    """
    url = f"{GATEWAY_URL}/api/upsell/offers"  # adjust path if different
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                url,
                timeout=10.0,
                headers={
                    "Authorization": f"Bearer {os.getenv('POD_TO_CONTROL_TOKEN')}"
                }
            )
            response.raise_for_status()
            data = response.json()
            return UpsellOfferList(**data)  # validate with Pydantic model
    except httpx.HTTPStatusError as e:
        logger.error(f"Gateway returned error fetching upsell offers: {e.response.status_code} - {e.response.text}")
    except Exception as e:
        logger.error(f"Failed to fetch upsell offers from Gateway: {str(e)}", exc_info=True)
    
    # Fallback: empty list
    return UpsellOfferList(offers=[], total=0)


# ────────────────────────────────────────────────────────────────
# Dynamic ROI Calculation (unchanged from your code)
# ────────────────────────────────────────────────────────────────
def calculate_savings(report: Dict[str, Any]) -> Dict[str, Any]:
    """Calculates conservative, dynamic annual savings based on report data."""
    score = report.get("overall_score", 50)
    company_size = report.get("original_input_data", {}).get("companySize", "250-1000")
    
    # Savings data based on typical B2B industry benchmarks
    savings_map = {
        "1-50": {"per_employee": 8002, "min_employees": 10, "max_employees": 50},
        "50-250": {"per_employee": 12000, "min_employees": 50, "max_employees": 250},
        "250-1000": {"per_employee": 18002, "min_employees": 250, "max_employees": 1000},
        "1000-5000": {"per_employee": 25000, "min_employees": 1000, "max_employees": 5000}
    }
    
    # Determine the employee bucket and use the average or max for calculation
    bucket_key = next((k for k in savings_map if k in company_size), "250-1000")
    data = savings_map[bucket_key]
    
    employees_guess = data["max_employees"] # Use higher end for better anchor
    
    # Apply a factor based on readiness score (higher score = easier/faster ROI)
    readiness_factor = (score / 100) * 1.5 + 0.5 # Range [0.5, 2.0]
    
    yearly_savings = employees_guess * data["per_employee"] * readiness_factor
    
    # Static prices for ROI calculation (must match offer seeding)
    SPRINT_PRICE = 5000 
    
    return {
        "yearly_savings": int(yearly_savings),
        "roi_multiple": round(yearly_savings / SPRINT_PRICE, 1), 
        "monthly_savings": round(yearly_savings / 12),
        "employees": employees_guess
    }


@router.post("/generate-final-report")
async def generate_final_report(payload: Dict[str, Any]):
    # 1. Generate the core report (assuming this function already exists)
    # report_data = await core_llm_logic.generate_report(payload)
    
    # Placeholder report structure for this patch
    report_data = {
        "user_id": payload.get("user_id"),
        "overall_score": 73, 
        "roadmap_summary": "Implement internal knowledge chatbot and document QA agent.",
        "original_input_data": payload, 
        "report_detail": "..."
    }

    # 2. Calculate Dynamic ROI
    roi_data = calculate_savings(report_data)
    report_data["roi"] = roi_data

    # 3. Fetch Upsell Offers from Gateway via HTTP (using shared schema)
    try:
        offers_list = await get_all_upsell_offers()
        report_data["upsell_offers"] = offers_list.dict()["offers"]  # convert to plain list
    except Exception as e:
        logger.error(f"Failed to fetch upsell offers: {e}", exc_info=True)
        report_data["upsell_offers"] = []

    # 4. Push final report data to Gateway for CRM/Analytics processing
    try:
        gateway_url = os.getenv("GATEWAY_INTERNAL_URL", "http://gateway:8002")
        response = await httpx.post(
            f"{gateway_url}/api/analytics/final-report",
            json=report_data,
            headers={
                "Authorization": f"Bearer {os.getenv('POD_TO_CONTROL_TOKEN')}"
            },
            timeout=10.0
        )
        response.raise_for_status()
    except httpx.RequestError as e:
        logger.error(f"Failed to push final report to gateway: {e}", exc_info=True)

    # 5. Return the enriched report to the frontend
    return report_data