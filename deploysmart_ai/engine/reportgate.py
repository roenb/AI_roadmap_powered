"""Which PDF a customer may download.

Every assessment gets two PDFs: the full report and a short summary ("lite"). The customer-facing download and the
e-mail attachment are the summary until the full report is released, either for everyone (DS_FULL_REPORT=public)
or for one assessment (an admin or the integration API sets `full_released`). Assessments created before this
change have no summary PDF; they were already delivered in full, so they keep serving the full one.
"""
from __future__ import annotations

from pathlib import Path


def _ok(p) -> bool:
    return bool(p) and Path(str(p)).is_file()


def released(a: dict, s) -> bool:
    return getattr(s, "full_report", "held") == "public" or bool(a.get("full_released"))


def customer_pdf(a: dict, s, *, lite: bool = False):
    """(path, is_lite) the customer may download, or (None, False)."""
    full, short = a.get("pdf"), a.get("pdf_lite")
    if lite:
        return (Path(short), True) if _ok(short) else (None, False)
    if released(a, s) or not _ok(short):
        return (Path(full), False) if _ok(full) else (None, False)
    return Path(short), True


def release_state(a: dict, s) -> dict:
    """What the results page needs to know, without exposing any path."""
    full = released(a, s)
    return {"full_released": full, "has_lite": _ok(a.get("pdf_lite")),
            "policy": getattr(s, "full_report", "held")}
