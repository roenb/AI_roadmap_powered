from gateway.app.services.experiment_engine import assign_variant

async def generate_linkedin_invite(profile: dict, user_context: dict):
    experiment = "INVITE_MESSAGING"
    variant = assign_variant(profile.get("user_id"), experiment)

    message = (
        f"Hi {profile.get('name')}, I thought this might resonate based on your background."
        if variant == "A"
        else f"Hi {profile.get('name')}, quick note — this might be useful for your next move."
    )[:300]

    return {
        "variant": variant,
        "message": message
    }
