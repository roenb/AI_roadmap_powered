from slowapi import Limiter
from slowapi.util import get_remote_address
import os

# Uses Redis if available, falls back to memory for dev
redis_url = os.getenv("REDIS_URL", "redis://redis:6379/0")
limiter = Limiter(key_func=get_remote_address, storage_uri=redis_url)