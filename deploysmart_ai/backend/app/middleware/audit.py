from fastapi import Request
from ..models.audit_log import AuditLog
from ..database import get_db

def log_action(action: str, request: Request, user=None):
    db = next(get_db())
    log = AuditLog(
        user_id=user.id if user else None,
        email=user.email if user else "anonymous",
        action=action,
        ip_address=request.client.host,
        user_agent=request.headers.get("user-agent"),
        metadata={}
    )
    db.add(log)
    db.commit()