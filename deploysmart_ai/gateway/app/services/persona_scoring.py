from gateway.app.services.persona_confidence import compute_confidence


def score_persona(survey: dict, profile: dict):
    persona = {
        "persona": survey.get("persona"),
        "traits": survey.get("traits", []),
        "signal_strength": len(survey.get("traits", [])) / 10
    }

    persona["confidence"] = compute_confidence(persona, None)
    return persona
