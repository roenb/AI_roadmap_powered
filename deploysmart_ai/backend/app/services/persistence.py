from sqlmodel import Session, select
from ..models.user import User, NewsletterSubscription
from ..db.session import engine
from datetime import datetime

# --- ENTERPRISE PERSISTENCE LAYER ---
# Replaces the JSON file logic with real SQL transactions

class DatabaseService:
    def upsert_user(self, provider_id: str, data: dict) -> dict:
        with Session(engine) as session:
            # Try to find existing user by email or provider_id
            statement = select(User).where(
                (User.email == data.get("email")) | 
                (User.provider_id == provider_id)
            )
            user = session.exec(statement).first()
            
            if not user:
                user = User(
                    email=data["email"],
                    provider_id=provider_id,
                    provider=data.get("provider", "local"),
                    created_at=datetime.utcnow()
                )
            
            # Update fields
            user.full_name = data.get("name", user.full_name)
            user.role = data.get("role", user.role)
            user.industry = data.get("industry", user.industry)
            user.updated_at = datetime.utcnow()
            
            session.add(user)
            session.commit()
            session.refresh(user)
            return user.dict()

    def get_user_by_email(self, email: str):
        with Session(engine) as session:
            return session.exec(select(User).where(User.email == email)).first()

    def subscribe_email(self, email: str, source: str = "web") -> bool:
        with Session(engine) as session:
            existing = session.exec(select(NewsletterSubscription).where(NewsletterSubscription.email == email)).first()
            if existing:
                if not existing.is_active:
                    existing.is_active = True
                    session.add(existing)
                    session.commit()
                    return True
                return False
            
            new_sub = NewsletterSubscription(email=email, source=source)
            session.add(new_sub)
            session.commit()
            return True

    def unsubscribe_email(self, email: str) -> bool:
        with Session(engine) as session:
            existing = session.exec(select(NewsletterSubscription).where(NewsletterSubscription.email == email)).first()
            if existing and existing.is_active:
                existing.is_active = False
                session.add(existing)
                session.commit()
                return True
            return False

db = DatabaseService()