from pydantic import BaseModel, Field
from typing import Dict, Optional, List

READINESS_FOLLOW_UP_QUESTIONS: List[Dict[str, str]] = [
    {
        "id": "deep_pain_bottleneck",
        "question": (
            "Can you describe the single most painful, repetitive bottleneck that your "
            "core operational team currently faces, which, if solved by AI, would unlock "
            "the highest measurable productivity or customer value?"
        ),
        "category": "problem_definition",
    },
    {
        "id": "talent_gaps",
        "question": (
            "Regarding your existing technical teams, what are the 3 most critical "
            "technical skill or talent gaps you foresee becoming major internal "
            "constraints when implementing the recommended AI projects?"
        ),
        "category": "key_resources",
    },
    {
        "id": "non_financial_costs",
        "question": (
            "Thinking about your AI goals, what non-financial costs "
            "(e.g. data migration effort, cultural friction, or regulatory risk) "
            "do you expect will absorb most of the initial project budget and energy?"
        ),
        "category": "cost_effort",
    },
    {
        "id": "governance_ethics",
        "question": (
            "Beyond listing regulations like GDPR or HIPAA, what specific governance "
            "or ethical challenge currently prevents your teams from freely leveraging "
            "high-value customer or proprietary data for new models or insights?"
        ),
        "category": "risk_mitigation",
    },
    {
        "id": "exec_success_metrics",
        "question": (
            "If your top AI goal is achieved in 12 months, what are the two numerical "
            "metrics that your Executive Leadership Team will use to declare the "
            "initiative a complete success?"
        ),
        "category": "forecasting",
    },
    # Two extra agent-specific high-signal questions:
    {
        "id": "agent_candidate_process",
        "question": (
            "Which workflows today already follow a clear set of rules/steps and "
            "could be delegated to an AI agent without human review on every single action?"
        ),
        "category": "ai_agents",
    },
    {
        "id": "agent_risk_tolerance",
        "question": (
            "For AI agents that can take actions in your systems (tickets, emails, "
            "CRM updates), what level of risk is acceptable (0–5%) for mistakes, and "
            "what types of errors are absolutely unacceptable?"
        ),
        "category": "ai_agents",
    },
]


class ReadinessBase(BaseModel):
    industry: str
    company_size: str
    infra: str
    ai_experience: str
    # ... keep your existing fields ...
    consent_anonymous_training: bool = Field(default=False)
    consent_contact_expert: bool = Field(default=False)


class ReadinessDeepDivePayload(BaseModel):
    """
    Payload containing follow-up answers that refine a previous readiness assessment.
    The keys MUST match READINESS_FOLLOW_UP_QUESTIONS[id].
    """
    readiness_id: str
    follow_up_answers: Dict[str, str] = Field(
        default_factory=dict,
        description="Map question_id -> free-text answer from user",
    )


class FinalReadinessReport(BaseModel):
    # existing report fields…
    id: str
    overall_score: float
    segments: Dict[str, float]
    recommendations: List[str]

    # NEW: persist follow-ups + enhanced flag
    follow_up_answers: Dict[str, str] = Field(default_factory=dict)
    enhanced_analysis: bool = Field(
        default=False,
        description="True once deep-dive answers have been applied to the report.",
    )
