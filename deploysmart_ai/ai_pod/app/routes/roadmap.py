import os
from fastapi import APIRouter, Depends, HTTPException, status, WebSocket # ADDED: WebSocket import
from fastapi.security import OAuth2PasswordRequestForm
from jose import jwt
from datetime import datetime, timedelta
from ..security.auth import get_secret_key, ALGORITHM, require_user
from ..utils.logging import logger

# FIXED: Changed tags to "roadmap" and added prefix="/roadmap"
router = APIRouter(prefix="/roadmap", tags=["roadmap"])

# ADDED: WebSocket endpoint to handle client connection at /api/roadmap/ws/generate
@router.websocket("/ws/generate")
async def websocket_roadmap_endpoint(websocket: WebSocket, user: dict = Depends(require_user)):
    await websocket.accept()
    try:
        logger.info(f"WebSocket connection established for roadmap generation for user {user['id']}.")

        # Placeholder logic: accept one message (form data) and provide feedback
        while True:
            # This is where the frontend sends its form data
            data = await websocket.receive_text()
            logger.info(f"Received data for roadmap generation: {data}")

            # Send an error back to signal it's a placeholder (or implement your stream)
            await websocket.send_json({
                "type": "error",
                "message": "WS Handler placeholder: Connection successful, but logic is pending backend implementation."
            })
            break # Close the connection after processing the first message

    except Exception as e:
        logger.error(f"WebSocket roadmap error: {e}")
    finally:
        await websocket.close()

# NOTE: The /login and /me endpoints below should ideally be in a separate auth.py file.
# Since they are here in your source, we keep them for compatibility.

@router.post("/login", response_model=dict)
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    logger.info(f"Login attempt for username {form_data.username}")
    # Mock user validation (replace with actual user DB check)
    if form_data.username == "test" and form_data.password == "test123":
        token_data = {
            "sub": "test-user-id",
            "exp": datetime.utcnow() + timedelta(hours=1)
        }
        token = jwt.encode(token_data, get_secret_key(), algorithm=ALGORITHM)
        logger.info(f"User {form_data.username} logged in")
        return {"access_token": token, "token_type": "bearer"}
    else:
        logger.error("Invalid login attempt")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

@router.get("/me", response_model=dict)
async def get_current_user(user: dict = Depends(require_user)):
    logger.info(f"Fetching user data for user {user['id']}")
    return user
