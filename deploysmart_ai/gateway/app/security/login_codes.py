import os
import secrets
from datetime import timedelta # ADDED: Required for robust time handling with redis-py
from typing import Optional, Dict, Any, Tuple
import json

from redis.asyncio import Redis

from ..utils.logging import logger

# Using timedelta(seconds=...) ensures the 'ex' parameter receives the exact type required by the library.
LOGIN_CODE_TTL = timedelta(seconds=int(os.getenv("LOGIN_CODE_TTL_SECONDS", "600")))  # 10 min default
LOGIN_CODE_PREFIX = "login_code:"
MAX_ATTEMPTS_PER_CODE = 5

# DEV_MAGIC_CODE constant and backdoor logic removed for production security compliance
# 


FREE_EMAIL_DOMAINS = {
    "gmail.com",
    "yahoo.com",
    "hotmail.com",
    "outlook.com",
    "icloud.com",
    "gmx.net",
    "web.de",
    "t-online.de",
}

def is_free_email(email: str) -> bool:
    """Check if the email domain is a free provider (i.e., not a business)."""
    domain = email.split("@")[-1].lower()
    return domain in FREE_EMAIL_DOMAINS


def _normalize_email(email: str) -> str:
    return email.strip().lower()


def _login_key(email: str) -> str:
    return f"{LOGIN_CODE_PREFIX}{_normalize_email(email)}"


def generate_login_code(length: int = 6) -> str:
    """Generate a numeric one-time code. Example: \"483921\"."""
    return "".join(secrets.choice("0123456789") for _ in range(length))


async def store_login_code(
    redis_client: Redis,
    email: str,
    code: str,
    metadata: Optional[Dict[str, Any]] = None,
) -> None:
    """Store a single-use login code for an email with TTL and metadata."""
    key = _login_key(email)
    payload = {
        "code": code,
        "attempts": 0,
        "metadata": metadata or {},
    }
    logger.info(f"Storing login code for {email} (ttl={LOGIN_CODE_TTL.total_seconds()}s)")
    # CRITICAL FIX: Pass the timedelta object (now defined globally as LOGIN_CODE_TTL)
    # The 'ex' parameter handles integer seconds OR timedelta object.
    await redis_client.set(
        key,
        json.dumps(payload),
        ex=LOGIN_CODE_TTL, # Use timedelta object
    )


async def verify_and_consume_code(
    redis_client: Redis,
    email: str,
    submitted_code: str,
) -> Tuple[bool, Optional[Dict[str, Any]], Optional[str]]:
    """Verify user code, delete it on success, and return (success, metadata, error_reason)."""
    key = _login_key(email)
    raw = await redis_client.get(key)

    # CRITICAL SECURITY FIX: DEV bypass code logic removed.

    if raw is None:
        logger.info(f"Login code for {email} not found or expired.")
        return False, None, "expired"

    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        await redis_client.delete(key) # Corrupted state
        return False, None, "expired"

    stored_code = str(payload.get("code", ""))
    attempts = int(payload.get("attempts", 0))
    metadata = payload.get("metadata") or {}

    if stored_code != submitted_code:
        attempts += 1
        if attempts >= MAX_ATTEMPTS_PER_CODE:
            await redis_client.delete(key)
            return False, None, "too_many_attempts"

        payload["attempts"] = attempts
        # Rate limit abuse check
        ttl_seconds = await redis_client.ttl(key)
        if ttl_seconds > 0:
            # When updating TTL, we can safely use the integer value 'ex' supports
            await redis_client.set(key, json.dumps(payload), ex=ttl_seconds)
        logger.warning(f"Login code mismatch for {email}. Attempt {attempts}/{MAX_ATTEMPTS_PER_CODE}")
        return False, None, "invalid"

    # Success – consume the code
    await redis_client.delete(key)
    logger.info(f"Login code for {email} successfully verified and consumed.")
    return True, metadata, None