def subscribe(payload):
    return {"status": "subscribed", "email": payload.get("email")}

def dispatch():
    return {"status": "newsletter_sent"}