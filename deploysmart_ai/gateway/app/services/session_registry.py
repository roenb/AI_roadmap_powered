from typing import Dict
from app.schemas.ai_pod_session import AIPodSession

class SessionRegistry:
    def __init__(self):
        self._sessions: Dict[str, AIPodSession] = {}

    def register(self, session: AIPodSession) -> None:
        self._sessions[session.session_id] = session

    def get(self, session_id: str) -> AIPodSession:
        return self._sessions[session_id]

    def all_sessions(self):
        return list(self._sessions.values())