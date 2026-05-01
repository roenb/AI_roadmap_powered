from fastapi import APIRouter, Request, Form, HTTPException, Depends
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
import hashlib
import os
import logging
from ..utils.database import get_db_connection

logger = logging.getLogger(__name__)

templates = Jinja2Templates(directory=os.path.join(os.getcwd(), "templates"))
router = APIRouter(prefix="/admin_auth", tags=["admin_auth"])

ADMIN_SECRET = os.getenv("ADMIN_SESSION_SECRET", "default-secret-change-me")

def verify_admin(username: str, password: str) -> bool:
    """Verifies admin credentials against the database."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Use parameterized query to prevent SQL injection
    cursor.execute("SELECT password_hash FROM admins WHERE username = ?", (username,))
    row = cursor.fetchone()
    conn.close()
    
    if row:
        password_hash = row[0]
        # Assuming SHA256 was used to seed the admin account
        input_hash = hashlib.sha256(password.encode()).hexdigest()
        if password_hash == input_hash:
            logger.info(f"Admin login successful for user: {username}")
            return True
    
    logger.warning(f"Admin login failed for user: {username}")
    return False

@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    """Displays the admin login page."""
    return templates.TemplateResponse("admin_login.html", {"request": request})

@router.post("/login")
async def login(request: Request, username: str = Form(), password: str = Form()):
    """Handles admin login submission."""
    if verify_admin(username, password):
        response = RedirectResponse("/admin", status_code=302)
        # Set a secure, HTTP-only session cookie
        response.set_cookie(key="admin_session", value=ADMIN_SECRET, httponly=True, max_age=3600)
        return response
        
    return templates.TemplateResponse("admin_login.html", {"request": request, "error": "Invalid credentials"})

@router.get("/logout")
async def logout():
    """Handles admin logout."""
    response = RedirectResponse("/admin_auth/login", status_code=302)
    response.delete_cookie(key="admin_session")
    return response

async def require_admin_auth(request: Request):
    """Dependency function to enforce admin session presence."""
    if request.cookies.get("admin_session") != ADMIN_SECRET:
        raise HTTPException(status_code=302, detail="Not authenticated", headers={
            "Location": "/admin_auth/login"
        })
