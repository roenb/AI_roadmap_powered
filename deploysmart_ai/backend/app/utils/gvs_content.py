import os

# CRITICAL: Content for the 'Ask Your CEO' package (gvs.md Section 8)
# Stored here as a central source of truth for the download endpoint.
CEO_DISCUSSION_STARTER_TEXT = """

--- AI READINESS: ASK YOUR CEO DISCUSSION STARTER ---

Your personalized AI Risk Forecast indicates immediate strategic action is necessary. 
Use these questions to begin an informed conversation with your leadership about AI risk and strategy.


## Discussion Points:

1. What percentage of our organization's total workflows are currently exposed to AI displacement, based on internal audit data?

2. Do we have a clearly defined, funded AI readiness and upskilling plan in place for 2024–2026? How is it communicated to employees?

3. How is leadership measuring AI risk, ROI, and opportunity cost across core job families and business units?

4. What skills should employees be learning to stay ahead of automation?

5. What ethical guardrails exist around the implementation of generative AI and workflow automation to protect both data and human capital?

6. What is the process for employees to initiate conversations about adopting new AI tools or proposing efficiency gains through automation?

---

To unlock a full 18-month AI roadmap and a detailed PDF report for your company, please visit:
{{ APP_ORIGIN }}/login
"""

def get_ceo_package_text() -> str:
    """Retrieves the static CEO discussion starter text, replacing dynamic variables."""
    app_origin = os.getenv("APP_ORIGIN", "http://localhost:3000")
    return CEO_DISCUSSION_STARTER_TEXT.replace('{{ APP_ORIGIN }}', app_origin)
