# deploysmart_ai_web_src/backend/src/ws_cluster.py
from fastapi import WebSocket, Depends
from ..app.security.auth import require_user_ws_token
from ..app.utils.logging import logger

async def websocket_cluster_endpoint(websocket: WebSocket, token: str = Depends(require_user_ws_token)):
    await websocket.accept()
    logger.info(f"WebSocket connection established for user {token['id']}")
    try:
        while True:
            data = await websocket.receive_text()
            await websocket.send_text(f"Echo: {data}")
    except Exception as e:
        logger.error(f"WebSocket error: {str(e)}")
        await websocket.close()
