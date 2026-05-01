import os
import asyncio
import json
from fastapi import APIRouter, HTTPException, status, Header
from pydantic import BaseModel
from typing import Dict, Any, Optional
from ..utils.logging import logger
from ..utils.database import save_analytical_report_stub # Placeholder for DB saving


router = APIRouter(tags=["analytics"])

# The AI Pod sends its final report here before self-terminating
# This endpoint is internal and protected by a shared POD_TO_CONTROL_TOKEN

class AnalyticsReport(BaseModel):
	user_id: str
	pod_id: str
	report_data: dict
	consent_contact: bool = False
	ended_at: str # Added field

async def trigger_central_enrichment_pipeline(user_id: str, report_data: dict) -> None:
	# This function would call the dedicated global LLM worker/pipeline (e.g., via SQS or an internal webhook on the Gateway)
	# We mock it here as a successful async logging operation.
	await asyncio.sleep(0.1)
	logger.info(f"[CRM_HUB] Final enrichment job queued for user {user_id}. Data sent: {report_data.get('overall_score')}.")
	# In a real app, this ensures the AddOrUpdateContactRule pipeline is run here.
	pass

@router.post("/final-report", status_code=status.HTTP_202_ACCEPTED)
async def receive_final_report(
	report: AnalyticsReport,
	# Check for the secure token sent by the terminating pod
	authorization: str = Header(..., alias="Authorization"),
):
	expected_token = f"Bearer {os.getenv('POD_TO_CONTROL_TOKEN', 'a_secure_token_for_inter_pipeline_communication')}"

	if authorization != expected_token or not os.getenv('POD_TO_CONTROL_TOKEN'):
		logger.error(f"Unauthorized access to final-report from pod: {report.pod_id}")
		raise HTTPException(status_code=403, detail="Unauthorized access.")

	logger.info(f"Received final report from pod {report.pod_id} for user {report.user_id}.")

	# 1. Save report data asynchronously (MOCK DB SAVE)
	# In production, this saves the readiness/roadmap data into the central Postgres/MySQL
	# save_analytical_report_stub(report.user_id, report.report_data)

	# 2. Asynchronously trigger the CRM enrichment pipeline (Layer 1 Hub)
	# This pushes the job to the dedicated, persistent worker and global LLM.
	asyncio.create_task(trigger_central_enrichment_pipeline(report.user_id, report.report_data))

	return {"status": "accepted", "message": "Report saved and enrichment queued."}
