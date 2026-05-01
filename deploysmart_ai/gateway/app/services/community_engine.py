from ..models.survey import CommunitySignal
from sqlalchemy.orm import Session

class CommunityEngine:
    """
    Calculates 'trust_risk' based on Likert scale submissions to pivot AI storytelling.
    """
    @staticmethod
    def recalculate_signals(db: Session, job_label: str):
        signals = db.query(CommunitySignal).filter_by(job_label=job_label).all()
        if not signals: return
        
        weights = {"Strongly Disagree": 1, "Disagree": 2, "Neutral": 3, "Agree": 4, "Strongly Agree": 5}
        total_score = sum(weights.get(s.agreement_level, 3) for s in signals)
        avg_agreement = total_score / len(signals)
        
        # Deviation from neutral (3.0)
        delta = (avg_agreement - 3.0) * 20
        
        return delta