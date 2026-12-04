# A simple in-memory database for demonstration purposes.
# This would be replaced with a real database like PostgreSQL or a cache like Redis.
from typing import Optional

db = {
    "readiness_scores": {},
    "roadmaps": {}
}

def get_readiness_score(user_id: str) -> Optional[int]:
    """Retrieves a readiness score from the mock database."""
    return db["readiness_scores"].get(user_id)
    
def save_readiness_score(user_id: str, score: int):
    """Saves a readiness score to the mock database."""
    db["readiness_scores"][user_id] = score
    
def get_roadmap(user_id: str) -> Optional[str]:
    """Retrieves a roadmap from the mock database."""
    return db["roadmaps"].get(user_id)
    
def save_roadmap(user_id: str, roadmap: str):
    """Saves a roadmap to the mock database."""
    db["roadmaps"][user_id] = roadmap
    
def clear_db():
    """Clears all data from the mock database."""
    db["readiness_scores"] = {}
    db["roadmaps"] = {}