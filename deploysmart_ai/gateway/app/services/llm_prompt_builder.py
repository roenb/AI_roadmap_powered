def build_prompt(base_prompt: str, persona: dict):
    confidence = persona.get("confidence", 0.5)

    modifier = (
        "Use assertive guidance." if confidence > 0.8 else
        "Use exploratory and cautious language." if confidence < 0.5 else
        "Use balanced professional tone."
    )

    return f"{modifier}\n\n{base_prompt}"
