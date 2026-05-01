# ai_pod/app/manifests/story_template.py
# Placeholder until you copy the real implementation
# Adjust fields/parameters to match what render_master_prompt actually needs

def render_master_prompt(
    occupation: str,
    severity_law: str,
    target_year: int,
    survey_signals: dict | None = None,
    raw_data: dict | None = None
) -> str:
    """Temporary placeholder prompt renderer."""
    return f"""
You are a master storyteller.
Occupation: {occupation}
Severity of legal/law context: {severity_law}
Target future year: {target_year}

Generate a short, engaging story based on the above.
"""