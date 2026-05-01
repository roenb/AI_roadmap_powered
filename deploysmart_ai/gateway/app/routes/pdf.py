from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from ..dependencies.redis_client import get_redis
from ..services.pdf_service import generate_pdf_report

router = APIRouter(prefix="/api/pdf", tags=["pdf"])

@router.post("/generate")
async def generate_pdf(report_data: dict):
    pdf_bytes = generate_pdf_report(report_data)
    filename = f"AI-Readiness-Report-{report_data.get('company','Unknown')}-{report_data.get('score',0)}%.pdf"
    
    return StreamingResponse(
        iter([pdf_bytes]),
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=\"{filename}\""}
    )
