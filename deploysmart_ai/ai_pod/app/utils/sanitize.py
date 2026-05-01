from typing import Any, Dict, List
import re

CONTROL_CHARS = re.compile(r"[\x00-\x08\x0B\x0C\x0E-\x1F]")


def _sanitize_str(s: str) -> str:
    """Remove control characters and fence markers.
    NOTE: This may alter content; consider refining if semantics are impacted."""
    s = CONTROL_CHARS.sub(" ", s)
    s = s.replace("```", "\u0964")
    return s.strip()


def sanitize_for_json_prompt(data: Any, max_len: int = 2000) -> Any:
    """Recursively sanitize values destined for JSON-only prompts."""
    if isinstance(data, str):
        s = _sanitize_str(data)
        if len(s) > max_len:
            s = s[: max_len - 3] + "..."
        return s
    if isinstance(data, list):
        return [sanitize_for_json_prompt(v, max_len=max_len) for v in data]
    if isinstance(data, dict):
        out: Dict[str, Any] = {}  # type: ignore[name-defined]
        for k, v in data.items():
            key = _sanitize_str(str(k))[:128]
            out[key] = sanitize_for_json_prompt(v, max_len=max_len)
        return out
    return data
