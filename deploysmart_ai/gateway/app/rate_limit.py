from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

# Initialize rate limiter using remote IP as the key
limiter = Limiter(key_func=get_remote_address)

def _rate_limit_handler(request: Request, exc: RateLimitExceeded):
  """
  Handle rate limit exceeded errors.
  Returns a JSON response with 429 status code.
  """
  return JSONResponse(status_code=429, content={"detail": "Rate limit exceeded"})

def configure_rate_limiter(app: FastAPI) -> None:
  """
  Attach SlowAPI limiter, middleware, and exception handler to the FastAPI app.
  """
  app.state.limiter = limiter
  app.add_exception_handler(RateLimitExceeded, _rate_limit_handler)
  app.add_middleware(SlowAPIMiddleware)
