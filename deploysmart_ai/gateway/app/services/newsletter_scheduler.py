from datetime import datetime, timedelta
from app.schemas.newsletter import NewsletterSubscription

class NewsletterScheduler:
    def schedule_weekly(self, email: str, persona_summary: str) -> NewsletterSubscription:
        return NewsletterSubscription(email=email, persona_summary=persona_summary, scheduled_for=datetime.utcnow() + timedelta(days=7))