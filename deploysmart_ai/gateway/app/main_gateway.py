from fastapi import FastAPI, Depends, Request, HTTPException
from fastapi.responses import JSONResponse
import httpx
import time
from .fleet_manager import FleetManager
from ...ai_pod.app.core.security import get_current_user
from ...ai_pod.app.models import User

app = FastAPI(title="DeploySmart Orchestrator Gateway")

@app.all("/api/pod/{path:path}")
async def proxy_to_pod(path: str, request: Request, user: User = Depends(get_current_user)):
    """
    The Smart Proxy. 
    1. Authentication Check (Central DB)
    2. Pod Check (Is it running?)
    3. Spawn (If dead)
    4. Forward Request
    """
    
    # 1. Orchestrate
    pod_info = FleetManager.get_or_create_pod(user.id, user.subscription_tier)
    
    if pod_info["status"] != "ready":
        # If spawning, we hold the connection for up to 20 seconds (Long Polling)
        # To giving the user that "Real Time" feel
        for _ in range(20):
            pod_info = FleetManager.get_or_create_pod(user.id, user.subscription_tier)
            if pod_info["status"] == "ready":
                break
            time.sleep(1)
            
        if pod_info["status"] != "ready":
             return JSONResponse(status_code=202, content={"message": "Pod launching... please retry in 5s"})

    # 2. Forward Traffic
    pod_ip = pod_info["ip"]
    pod_url = f"http://{pod_ip}:8000"
    
    async with httpx.AsyncClient() as client:
        try:
            # Replicate the request to the internal pod
            resp = await client.request(
                method=request.method,
                url=f"{pod_url}/{path}",
                headers=request.headers.raw,
                params=request.query_params,
                json=await request.json() if await request.body() else None
            )
            return JSONResponse(content=resp.json(), status_code=resp.status_code)
        except Exception as e:
            return JSONResponse(status_code=502, content={"detail": "Pod Communication Failed"})

@app.post("/api/v1/user/enter_lottery")
async def enter_lottery(email: str):
    """
    The 'Lottery' Entry Mechanism.
    """
    # Mock Logic: Random selection
    import random
    if random.random() > 0.7:
        return {"status": "won", "message": "Access Granted. Pod allocated."}
    else:
        return {"status": "queued", "message": "You are #4,201 on the waitlist."}