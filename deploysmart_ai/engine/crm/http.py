"""The one HTTP function every CRM connector uses (tests replace `request`). Never logs bodies or headers."""
from __future__ import annotations

import json
from typing import Any, Dict, Optional, Tuple

import httpx


class CRMError(Exception):
    """A CRM/bridge call failed. `retry` tells the outbox whether trying again can help."""

    def __init__(self, msg: str, status: int = 0, retry: bool = True, body: Any = None):
        super().__init__(msg)
        self.status, self.retry, self.body = status, retry, body


def _request(method: str, url: str, *, headers: Optional[Dict[str, str]] = None, json_body: Any = None,
             data: Any = None, content: Optional[bytes] = None, files: Any = None, timeout: float = 20.0) -> Tuple[int, Any]:
    with httpx.Client(timeout=timeout, follow_redirects=False) as c:
        r = c.request(method, url, headers=headers or {}, json=json_body, data=data, content=content, files=files)
    try:
        body = r.json() if r.content else {}
    except (ValueError, json.JSONDecodeError):
        body = {"_raw": r.text[:300]}
    return r.status_code, body


request = _request


def call(method: str, url: str, ok=(200, 201, 202, 204), **kw) -> Any:
    """request() + status handling: 408/425/429/5xx and network errors are retryable, other 4xx are not."""
    try:
        st, body = request(method, url, **kw)
    except httpx.HTTPError as e:
        raise CRMError(f"{method} {url.split('?')[0]}: {type(e).__name__}", 0, True)
    if st in ok:
        return body
    retry = st in (0, 408, 425, 429) or st >= 500
    detail = body.get("detail") if isinstance(body, dict) else None
    raise CRMError(f"{method} {url.split('?')[0]} -> {st}" + (f": {str(detail)[:160]}" if detail else ""), st, retry, body)
