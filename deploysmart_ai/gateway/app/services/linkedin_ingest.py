def normalize_linkedin_profile(raw: dict) -> dict:
    """Normalize pasted or scraped LinkedIn profile data."""
    return {
        "name": raw.get("name"),
        "headline": raw.get("headline"),
        "current_role": raw.get("current_role"),
        "company": raw.get("company"),
        "location": raw.get("location"),
        "summary": raw.get("summary"),
        "experience": raw.get("experience", []),
    }
