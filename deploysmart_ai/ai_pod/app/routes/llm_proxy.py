from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
import requests
import json
import os
import time
import threading
import psutil
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from jose import jwt
from ..security.auth import get_secret_key, ALGORITHM, require_user # Re-use your existing auth logic
from ..utils.logging import logger

router = APIRouter(prefix="/llm/v1", tags=["llm_proxy"])

# --- Configuration (Pulled from Dockerfile ENV) ---
# Use 127.0.0.1 since Ollama runs inside the same backend container
OLLAMA_HOST = os.getenv("LLM_INTERNAL_URL", "http://127.0.0.1:11434/v1") 
MODEL_NAME = os.getenv("DEFAULT_MODEL_NAME", "llama3.2:1b")

# Auth configuration (use your app's main JWT settings)
USE_OAUTH = False # We skip full OAuth for this proxy endpoint for simplicity, but auth is required via dependency
SECRET_KEY = get_secret_key()
ALGORITHM = os.getenv("ALGORITHM", "HS256")
TOKEN_EXPIRATION_MINUTES = 30 # Defaulting to 30 mins

# --- Pydantic Models for LLM API ---

class ChatRequest(BaseModel):
    model: str = Field(default=MODEL_NAME, description="The model to use, defaults to the internal model.")
    messages: List[Dict[str, str]]
    temperature: float = 0.7
    top_p: float = 0.9
    top_k: int = 50
    max_tokens: int = 4096 # Use a high default max_tokens for analysis

# --- Helper Functions (Simplified and Synchronous for requests.post) ---

def _validate_token(token: str):
    """Placeholder for synchronous token validation."""
    if not token:
        raise HTTPException(status_code=401, detail="Missing authorization token")
    # You can add full JWT validation here if needed, but for now, rely on FastAPI's outer require_user if token is required.
    pass

def _wait_for_ollama(max_retries=60, delay=6):
    """Blocks until the internal Ollama service is available."""
    internal_tags_url = OLLAMA_HOST.replace("/v1", "/api/tags")
    for attempt in range(max_retries):
        try:
            response = requests.get(internal_tags_url, timeout=5)
            if response.status_code == 200:
                logger.info("✅ Ollama is available.")
                return True
        except requests.ConnectionError:
            logger.warning(f"⚠️ Ollama is not ready yet. Retrying... ({attempt + 1}/{max_retries})")
        time.sleep(delay)
    logger.error("❌ Ollama failed to start.")
    return False

# Ensure Ollama is ready when the router loads (this will run once at startup)
_wait_for_ollama()


# --- Endpoint Implementation ---

@router.post("/chat/completions")
async def chat_completion(
    request: ChatRequest, 
    user: dict = Depends(require_user)
):
    """
    Forwards a chat completion request to the internal Ollama service.
    
    This endpoint mimics the OpenAI chat completion format for compatibility 
    with various LLM tools.
    """
    
    # We must replace /v1/chat/completions with the actual Ollama API route /api/chat
    ollama_chat_url = OLLAMA_HOST.replace("/v1", "/api/chat")
    
    # Use the model requested or the default
    model_to_use = request.model or MODEL_NAME

    try:
        start_time = time.time()
        
        # Build the payload for the internal Ollama API
        payload = {
            "model": model_to_use,
            "messages": request.messages,
            "temperature": request.temperature,
            "top_p": request.top_p,
            "top_k": request.top_k,
            "stream": False, # Enforce non-streaming for now, easier to integrate.
        }
        
        # Use synchronous requests library, as the original logic did
        response = requests.post(
            ollama_chat_url,
            json=payload,
            timeout=60.0
        )
        response.raise_for_status()

        response_data = response.json()
        
        if response_data.get("done") is False and not response_data.get("message"):
            logger.error(f"Ollama failed to complete request: {response.text}")
            raise HTTPException(status_code=500, detail="LLM request failed to complete.")

        full_message = response_data.get("message", {}).get("content", "")
        
        # --- Metrics and Response Formatting ---
        prompt_tokens = sum(len(m.get("content", "").split()) for m in request.messages)
        completion_tokens = len(full_message.split())
        duration = time.time() - start_time

        return {
            "id": "chatcmpl-ai-roadmap-id",
            "object": "chat.completion",
            "created": int(time.time()),
            "model": model_to_use,
            "usage": {
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": prompt_tokens + completion_tokens
            },
            "choices": [{
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": full_message
                },
                "finish_reason": response_data.get("done", True) and "stop" or "length"
            }],
            "response_time": round(duration, 3)
        }
    except requests.exceptions.RequestException as e:
        logger.error(f"❌ Ollama/HTTP Request Error: {e}")
        raise HTTPException(status_code=503, detail=f"LLM service unavailable or failed to respond: {e}")
    except Exception as e:
        logger.error(f"❌ Error generating chat response: {e}")
        raise HTTPException(status_code=500, detail="Internal error during response generation.")