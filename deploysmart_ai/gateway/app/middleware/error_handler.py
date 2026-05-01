# gateway/app/middleware/error_handler.py
from fastapi import Request, HTTPException
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
import logging
import uuid

logger = logging.getLogger("error")

class ErrorHandlerMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        request.state.request_id = str(uuid.uuid4())[:8]
        try:
            response = await call_next(request)
            return response
        except HTTPException as e:
            logger.error(f"HTTP {e.status_code} {request.method} {request.url} | {e.detail} | req:{request.state.request_id}")
            return JSONResponse(status_code=e.status_code, content={"error": e.detail, "request_id": request.state.request_id})
        except Exception as e:
            logger.exception(f"Unhandled error | {request.method} {request.url} | req:{request.state.request_id}")
            return JSONResponse(
                status_code=500,
                content={"error": "Internal server error", "request_id": request.state.request_id}
            )
