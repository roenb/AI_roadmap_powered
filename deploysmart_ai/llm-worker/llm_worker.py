import os
import json
import logging
import httpx
import redis.asyncio as redis
from fastapi import FastAPI, Request, HTTPException

# Configure logging consistently
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('LLMWorker')

app = FastAPI(title="LLM Worker - Scalable Inference Node")

# Configuration from environment
MODEL_CPU = os.getenv("LLM_MODEL_CPU", "llama3.2:1b")
MODEL_GPU = os.getenv("LLM_MODEL_GPU", "llama3.2:8b")
# NOTE: For local dev, these point to the separate Ollama containers in docker-compose.yml
OLLAMA_CPU_URL = os.getenv("OLLAMA_CPU_URL", "http://ollama-cpu:11434")
OLLAMA_GPU_URL = os.getenv("OLLAMA_GPU_URL", "http://ollama-gpu:11434")

# Redis client (used for queue monitoring in production/KEDA, here for local stub)
REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6377")
# r = redis.from_url(REDIS_URL, decode_responses=True) # Commented out for cleaner local stub


@app.post("/generate")
async def generate(req: Request):
    """Routes the request based on complexity to the appropriate LLM backend (CPU or GPU)."""
    try:
        data = await req.json()
        prompt = data.get("prompt", "")
        user_model = data.get("model", MODEL_CPU) # Model request from client/router
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON payload")

    if not prompt:
        raise HTTPException(status_code=400, detail="Prompt is required")

    # Complexity Routing Logic (CRITICAL for cost optimization)
    # Check for long context or explicit request for heavy lift
    is_heavy_task = len(prompt) > 50000 or "128k" in user_model.lower() or "8b" in user_model.lower()

    if is_heavy_task:
        backend_url = f"{OLLAMA_GPU_URL}/api/generate"
        model_name = MODEL_GPU
        logger.info(f"Routing HEAVY task ({len(prompt)} chars) to GPU backend: {OLLAMA_GPU_URL}")
    else:
        backend_url = f"{OLLAMA_CPU_URL}/api/generate"
        model_name = MODEL_CPU
        logger.info(f"Routing standard task to CPU backend: {OLLAMA_CPU_URL}")

    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            resp = await client.post(backend_url, json={
                "model": model_name,
                "prompt": prompt,
                "stream": False
            })
            resp.raise_for_status()
            return resp.json()

    except httpx.RequestError as e:
        logger.error(f"LLM Backend request failed: {e}")
        raise HTTPException(status_code=503, detail="LLM backend service unavailable")
    except Exception as e:
        logger.error(f"Generation failed: {e}")
        raise HTTPException(status_code=500, detail="Generation error")
