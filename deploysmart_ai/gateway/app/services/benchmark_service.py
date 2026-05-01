# gateway/app/services/benchmark_service.py
import statistics
from datetime import datetime
from typing import Dict, Any
from redis.asyncio import Redis

PUBLIC_BENCHMARKS = { "Financial Services": {"avg": 68, "top_10": 88}, "Healthcare": {"avg": 52, "top_10": 78}, "Manufacturing": {"avg": 61, "top_10": 85}, "Retail": {"avg": 59, "top_10": 82}, "Technology": {"avg": 74, "top_10": 92}, "Other": {"avg": 58, "top_10": 82} }

async def record_score(rdb: Redis, industry: str, score: int):
    industry = industry.title()
    if industry not in PUBLIC_BENCHMARKS: industry = "Other"
    await rdb.rpush(f"scores:{industry}", score)
    await rdb.ltrim(f"scores:{industry}", -5000, -1)

async def get_ranking(industry: str, score: int, rdb: Redis) -> dict:
    industry = industry.title()
    if industry not in PUBLIC_BENCHMARKS: industry = "Other"
    public = PUBLIC_BENCHMARKS[industry]
    live = [int(x) for x in await rdb.lrange(f"scores:{industry}", 0, -1)] or []
    avg = round(statistics.mean(live), 1) if len(live) >= 10 else public["avg"]
    percentile = sum(1 for s in live if s < score) / len(live) * 100 if live else (score / public["top_10"] * 90)
    return {"avg": avg, "you_beat": round(100 - percentile, 1), "message": f"Top {round(100 - percentile)}% of {industry}"}
