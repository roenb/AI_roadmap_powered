import hashlib
from ..services.gating_service import AIPodGatingService

class SessionResolver:
    @staticmethod
    async def resolve_session(user=None, invite_token=None):
        # 1. INVITE BYPASS: Guaranteed AI-Pod access
        if invite_token:
            return {"tier": "curated", "pod_eligible": True, "method": "invite"}

        # 2. LOTTERY LOGIC: 15% of newsletter/account holders
        if user:
            user_hash = int(hashlib.sha256(user.email.encode()).hexdigest(), 16) % 100
            if user_hash < 15 or user.is_premium:
                return {"tier": "curated", "pod_eligible": True, "method": "lottery"}

        # 3. FALLBACK: Static Data for everyone else
        return {"tier": "static", "pod_eligible": False, "method": "anonymous"}