# Vendored from the SmartTasks bridge 1.6.0 app/sales/slots.py (same engine for both booking modes). Do not edit here.
"""Slot engine: pure functions, no I/O. Working hours live in each rep's own time zone; everything else is UTC.

A rep is bookable at start S for D minutes when
  - [S, S+D) lies inside one of the rep's working intervals that day (local wall clock, DST-correct),
  - S >= now + notice and S < now + horizon,
  - no busy interval overlaps [S - buffer, S + D + buffer),
  - the rep has fewer than max_per_day bookings on that local day.
Slots start on a grid of `step` minutes counted from the start of each working interval.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, timezone
from typing import Dict, Iterable, List, Optional, Sequence, Tuple
from zoneinfo import ZoneInfo

UTC = timezone.utc
DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
Interval = Tuple[datetime, datetime]


@dataclass
class RepHours:
    rep_id: str
    timezone: str
    hours: Dict[str, List[List[str]]]                 # {"mon": [["09:00", "12:00"], ["13:00", "17:00"]], ...}
    holidays: List[str] = field(default_factory=list)  # ["2027-12-24", ...] local dates
    max_per_day: int = 0                               # 0 = no limit
    priority: int = 100                                # lower = preferred


def _hm(s: str) -> time:
    h, m = s.split(":")
    if h == "24" and m == "00":
        return time(23, 59, 59)
    return time(int(h), int(m))


def working_intervals(rep: RepHours, start: datetime, end: datetime, clip: bool = True) -> List[Interval]:
    """The rep's working intervals (UTC) that intersect [start, end), clipped to it unless clip=False.
    Local wall-clock hours, correct across DST."""
    tz = ZoneInfo(rep.timezone)
    out: List[Interval] = []
    d = start.astimezone(tz).date() - timedelta(days=1)
    last = end.astimezone(tz).date() + timedelta(days=1)
    hol = set(rep.holidays or [])
    while d <= last:
        if d.isoformat() not in hol:
            for a, b in rep.hours.get(DAYS[d.weekday()], []):
                s = datetime.combine(d, _hm(a), tz).astimezone(UTC)
                e = datetime.combine(d, _hm(b), tz).astimezone(UTC)
                # a wall-clock time inside the spring-forward gap does not exist; zoneinfo resolves it forward,
                # which can make an interval empty or inverted: skip those
                if e > s and e > start and s < end:
                    out.append((max(s, start), min(e, end)) if clip else (s, e))
        d += timedelta(days=1)
    return sorted(out)


def _overlaps(a0: datetime, a1: datetime, busy: Sequence[Interval]) -> bool:
    return any(b0 < a1 and a0 < b1 for b0, b1 in busy)


def local_day(rep: RepHours, t: datetime) -> date:
    return t.astimezone(ZoneInfo(rep.timezone)).date()


def free_starts(rep: RepHours, busy: Sequence[Interval], window: Interval, *, duration_min: int, step_min: int,
                buffer_min: int, notice_min: int, horizon_days: int, now: datetime,
                booked_per_day: Optional[Dict[date, int]] = None) -> List[datetime]:
    """Bookable start times for one rep inside window (UTC)."""
    dur, step, buf = timedelta(minutes=duration_min), timedelta(minutes=step_min), timedelta(minutes=buffer_min)
    lo = max(window[0], now + timedelta(minutes=notice_min))
    hi = min(window[1], now + timedelta(days=horizon_days))
    if hi <= lo:
        return []
    booked = dict(booked_per_day or {})
    out: List[datetime] = []
    for ws, we in working_intervals(rep, lo, hi, clip=False):
        s = ws                                   # grid anchored at the interval start: 09:00, 09:30, ...
        while s + dur <= we:
            if lo <= s < hi and not _overlaps(s - buf, s + dur + buf, busy):
                if not rep.max_per_day or booked.get(local_day(rep, s), 0) < rep.max_per_day:
                    out.append(s)
            s += step
    return sorted(set(out))


def merge(per_rep: Dict[str, List[datetime]]) -> Dict[datetime, List[str]]:
    """start -> rep ids free at that start (unsorted; the booking step decides who gets it)."""
    out: Dict[datetime, List[str]] = {}
    for rid, starts in per_rep.items():
        for s in starts:
            out.setdefault(s, []).append(rid)
    return dict(sorted(out.items()))


def choose_rep(candidates: Iterable[RepHours], start: datetime, booked_per_rep_day: Dict[Tuple[str, date], int]) -> List[str]:
    """Order of preference for a start: fewest bookings that local day, then priority, then a stable spread so the
    same rep does not always win ties."""
    import hashlib
    def key(r: RepHours):
        n = booked_per_rep_day.get((r.rep_id, local_day(r, start)), 0)
        spread = hashlib.sha256(f"{r.rep_id}|{start.isoformat()}".encode()).hexdigest()
        return (n, r.priority, spread)
    return [r.rep_id for r in sorted(candidates, key=key)]


def parse_utc(v: str) -> datetime:
    """ISO 8601 or 'YYYY-MM-DD HH:MM:SS' (SuiteCRM, UTC) -> aware UTC datetime."""
    s = str(v).strip().replace("Z", "+00:00")
    if " " in s and "T" not in s:
        s = s.replace(" ", "T", 1)
    d = datetime.fromisoformat(s)
    return (d if d.tzinfo else d.replace(tzinfo=UTC)).astimezone(UTC)


def iso(d: datetime) -> str:
    return d.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def crm_dt(d: datetime) -> str:
    """SuiteCRM V8 datetime (UTC, no offset)."""
    return d.astimezone(UTC).strftime("%Y-%m-%d %H:%M:%S")
