import sqlite3
import os
import json
import httpx  # for HTTP requests to Gateway
from pathlib import Path
from typing import Optional, Dict, Any, List

# NOTE: This file is the Layer 2 (AI POD) persistence module.
# All persistence functions push to Layer 1 Gateway service via HTTP.

DATABASE_FILE = "sqlite.db"
BASE_DIR = Path(__file__).resolve().parent.parent.parent

GATEWAY_URL = os.getenv("GATEWAY_INTERNAL_URL", "http://gateway:8001")

def get_db_connection():
    db_path = os.path.join(BASE_DIR, DATABASE_FILE)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

def create_tables():
    # Only create tables necessary for *transient* data (local SQLite)
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_consents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            session_id TEXT,
            consent_type TEXT NOT NULL,
            is_given BOOLEAN NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            consent_version TEXT
        )
    """)
    conn.commit()
    conn.close()

# Local consent saving (sync, kept as-is)
def save_user_consent(user_id: str, session_id: str, consent_type: str, is_given: bool, consent_version: str = "1.0"):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO user_consents (user_id, session_id, consent_type, is_given, consent_version) VALUES (?, ?, ?, ?, ?)",
        (user_id, session_id, consent_type, is_given, consent_version)
    )
    conn.commit()
    conn.close()

# ────────────────────────────────────────────────────────────────
# REAL async analytics saving (uses await + AsyncClient)
# ────────────────────────────────────────────────────────────────

async def save_analytical_report(report: Dict[str, Any]) -> int:
    """Push analytical report to Gateway analytics endpoint (async)."""
    url = f"{GATEWAY_URL}/api/analytics/report"
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=report, timeout=10.0)
            response.raise_for_status()
            result = response.json()
            return result.get("report_id", 1)  # Return central report ID
    except httpx.HTTPError as e:
        print(f"[ERROR] Failed to save analytical report to Gateway: {e}")
        return 0  # Error code
    except Exception as e:
        print(f"[ERROR] Unexpected error in save_analytical_report: {e}")
        return 0

# ────────────────────────────────────────────────────────────────
# Sync wrappers for callers that are not async (e.g. analytics.py sync endpoints)
# These run the async function in an event loop
# ────────────────────────────────────────────────────────────────

def save_readiness_score(user_id: str, score_data: Dict[str, Any]) -> int:
    """Sync wrapper — pushes readiness score to Gateway."""
    import asyncio
    return asyncio.run(
        save_analytical_report({"type": "readiness_score", "user_id": user_id, "data": score_data})
    )

def save_roadmap(user_id: str, roadmap: str, analysis_breakdown: Optional[List[Dict[str, Any]]] = None) -> int:
    """Sync wrapper — pushes roadmap to Gateway."""
    import asyncio
    data = {"roadmap": roadmap, "analysis_breakdown": analysis_breakdown or []}
    return asyncio.run(
        save_analytical_report({"type": "roadmap", "user_id": user_id, "data": data})
    )

def save_full_readiness_report(user_id: str, report: Dict[str, Any]) -> int:
    """Sync wrapper — pushes full readiness report to Gateway."""
    import asyncio
    return asyncio.run(
        save_analytical_report({"type": "full_readiness_report", "user_id": user_id, "data": report})
    )

# ────────────────────────────────────────────────────────────────
# Delete functions (sync wrappers)
# ────────────────────────────────────────────────────────────────

def delete_readiness_report_by_id(report_id: int):
    """Sync wrapper — pushes delete request to Gateway."""
    import asyncio
    url = f"{GATEWAY_URL}/api/analytics/report/{report_id}"
    asyncio.run(_delete_report(url))

async def _delete_report(url: str):
    async with httpx.AsyncClient() as client:
        await client.delete(url)

# ────────────────────────────────────────────────────────────────
# The missing function that was causing the import error in analytics.py
# Kept sync (no await) so analytics.py import succeeds
# ────────────────────────────────────────────────────────────────
def save_analytical_report_stub(report: Dict[str, Any]) -> bool:
    """Stub: In real system this would push to Gateway analytics endpoint.
    For now, it prints and simulates success.
    """
    print("[STUB] Saving analytical report to Gateway:", report)
    # Optional: uncomment to use real async save when ready
    # return save_analytical_report(report) > 0
    return True  # Simulate success