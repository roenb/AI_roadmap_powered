import logging
from fastapi import FastAPI, Request, Response
from .routes import health, forecast, labor, invariants

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="deploysmart_ai Framework VOS API", version="5.0.0")

@app.middleware("http")
async def inject_governance_headers(request: Request, call_next):
    """
    Middleware to inject deploysmart_ai Framework constraints into all responses.
    Ensures that consuming IT systems can see the active safety layers.
    """
    response = await call_next(request)
    # Inject current active layer and pressure constants for enterprise ingest
    response.headers["X-deploysmart_ai-Active-Layer"] = "3.5"
    response.headers["X-deploysmart_ai-Pressure-Limit"] = "0.85"
    response.headers["X-deploysmart_ai-Market-Context"] = "757B_USD"
    return response

app.include_router(health.router)
app.include_router(forecast.router, prefix="/api/v1/forecast")
app.include_router(labor.router, prefix="/api/v1/labor")
app.include_router(invariants.router, prefix="/api/v1/invariants") # New executable registry

@app.get("/")
async def root():
    return {
        "system": "deploysmart_ai VOS",
        "status": "Engine Calibrated",
        "payout_strategy": "Entropy-Increasing-Reset"
    }