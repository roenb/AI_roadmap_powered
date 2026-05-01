from fastapi import APIRouter, Depends, Response, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime
from typing import Optional, Dict
import io
import csv

# NOTE: Replace with actual imports from your project structure
from app.db import get_db
from app.models.requests import SkillPlanRequest, TeamRoadmapRequest

router = APIRouter(prefix="/api/admin/requests", tags=["Admin Requests"])

FREE_EMAIL_DOMAINS = {"gmail.com", "hotmail.com", "outlook.com", "yahoo.com", "icloud.com", "protonmail.com"}

def parse_date(date_str: Optional[str]):
    if not date_str: return None
    try:
        return datetime.fromisoformat(date_str)
    except Exception:
        return None


# --------- FILTERED LISTS ---------

@router.get("/skills")
async def list_skill_plan_requests(
    db: Session = Depends(get_db),
    limit: int = 100,
    offset: int = 0,
    occupation: Optional[str] = None,
    company_domain: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
):
    q = db.query(SkillPlanRequest)

    if occupation:
        q = q.filter(SkillPlanRequest.occupation.ilike(f"%{occupation}%"))

    if company_domain:
        q = q.filter(SkillPlanRequest.email.ilike(f"%@{company_domain}"))

    start = parse_date(date_from)
    end = parse_date(date_to)
    if start:
        q = q.filter(SkillPlanRequest.created_at >= start)
    if end:
        q = q.filter(SkillPlanRequest.created_at <= end)

    rows = (
        q.order_by(SkillPlanRequest.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    return [
        {
            "id": r.id,
            "email": r.email,
            "occupation": r.occupation,
            "skills": r.skills_json,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.get("/roadmaps")
async def list_team_roadmap_requests(
    db: Session = Depends(get_db),
    limit: int = 100,
    offset: int = 0,
    occupation: Optional[str] = None,
    company_domain: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
):
    q = db.query(TeamRoadmapRequest)

    if occupation:
        q = q.filter(TeamRoadmapRequest.occupation.ilike(f"%{occupation}%"))

    if company_domain:
        q = q.filter(TeamRoadmapRequest.email.ilike(f"%@{company_domain}"))

    start = parse_date(date_from)
    end = parse_date(date_to)
    if start:
        q = q.filter(TeamRoadmapRequest.created_at >= start)
    if end:
        q = q.filter(TeamRoadmapRequest.created_at <= end)

    rows = (
        q.order_by(TeamRoadmapRequest.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    return [
        {
            "id": r.id,
            "email": r.email,
            "occupation": r.occupation,
            "company_name": r.company_name,
            "maturity_score": r.maturity_score,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


# --------- CSV EXPORTS ---------

@router.get("/skills.csv")
async def export_skill_plan_csv(
    db: Session = Depends(get_db),
    occupation: Optional[str] = None,
    company_domain: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
):
    q = db.query(SkillPlanRequest)

    if occupation:
        q = q.filter(SkillPlanRequest.occupation.ilike(f"%{occupation}%"))

    if company_domain:
        q = q.filter(SkillPlanRequest.email.ilike(f"%@{company_domain}"))

    start = parse_date(date_from)
    end = parse_date(date_to)
    if start:
        q = q.filter(SkillPlanRequest.created_at >= start)
    if end:
        q = q.filter(SkillPlanRequest.created_at <= end)

    rows = q.order_by(SkillPlanRequest.created_at.desc()).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["id", "email", "occupation", "skills", "created_at"])

    for r in rows:
        skills_str = ", ".join(
            [s.get("name", "") for s in (r.skills_json or [])]
        )
        writer.writerow(
            [
                r.id,
                r.email,
                r.occupation,
                skills_str,
                r.created_at.isoformat(),
            ]
        )

    return Response(
        content=output.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=skill_plan_requests.csv"},
    )


@router.get("/roadmaps.csv")
async def export_roadmap_csv(
    db: Session = Depends(get_db),
    occupation: Optional[str] = None,
    company_domain: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
):
    q = db.query(TeamRoadmapRequest)

    if occupation:
        q = q.filter(TeamRoadmapRequest.occupation.ilike(f"%{occupation}%"))

    if company_domain:
        q = q.filter(TeamRoadmapRequest.email.ilike(f"%@{company_domain}"))

    start = parse_date(date_from)
    end = parse_date(date_to)
    if start:
        q = q.filter(TeamRoadmapRequest.created_at >= start)
    if end:
        q = q.filter(TeamRoadmapRequest.created_at <= end)

    rows = q.order_by(TeamRoadmapRequest.created_at.desc()).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        ["id", "email", "occupation", "company_name", "maturity_score", "created_at"]
    )

    for r in rows:
        writer.writerow(
            [
                r.id,
                r.email,
                r.occupation,
                r.company_name or "",
                r.maturity_score or "",
                r.created_at.isoformat(),
            ]
        )

    return Response(
        content=output.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=team_roadmap_requests.csv"},
    )


# --------- CHAMPIONS AGGREGATION ---------

def extract_domain(email: str) -> Optional[str]:
    if "@" not in email:
        return None
    domain = email.split("@", 1)[1].lower()
    if domain in FREE_EMAIL_DOMAINS:
        return None
    return domain

@router.get("/champions")
async def champions(
    db: Session = Depends(get_db),
    min_requests: int = 2,
    company_domain: Optional[str] = None,
):
    """
    Aggregate across skill plan + roadmap requests to find individuals
    and domains leaning hardest into AI.
    """
    skill_rows = db.query(SkillPlanRequest).all()
    roadmap_rows = db.query(TeamRoadmapRequest).all()

    champions: Dict[str, Dict] = {}

    def add_request(email: str, occupation: str, created_at, is_roadmap: bool):
        domain = extract_domain(email)
        if not domain:
            return

        if company_domain and domain != company_domain.lower():
            return

        key = f"{email.lower()}|{domain}"
        entry = champions.get(key)
        if not entry:
            entry = {
                "email": email,
                "company_domain": domain,
                "occupations": set(),
                "plans_count": 0,
                "roadmaps_count": 0,
                "last_requested": created_at,
            }
            champions[key] = entry

        entry["occupations"].add(occupation)
        if is_roadmap:
            entry["roadmaps_count"] += 1
        else:
            entry["plans_count"] += 1
        if created_at > entry["last_requested"]:
            entry["last_requested"] = created_at

    for r in skill_rows:
        add_request(r.email, r.occupation, r.created_at, is_roadmap=False)

    for r in roadmap_rows:
        add_request(r.email, r.occupation, r.created_at, is_roadmap=True)

    results = []
    for entry in champions.values():
        total = entry["plans_count"] + entry["roadmaps_count"]
        if total < min_requests:
            continue
        results.append(
            {
                "email": entry["email"],
                "company_domain": entry["company_domain"],
                "occupations": sorted(list(entry["occupations"])),
                "plans_count": entry["plans_count"],
                "roadmaps_count": entry["roadmaps_count"],
                "total_requests": total,
                "last_requested": entry["last_requested"].isoformat(),
            }
        )

    results.sort(key=lambda x: x["total_requests"], reverse=True)
    return results
