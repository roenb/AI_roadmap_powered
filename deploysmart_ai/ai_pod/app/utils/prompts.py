from html import escape

def sanitize_input(text):
    if not isinstance(text, str):
        return text
    return escape(text.replace('"', '').replace('`', ''))

def get_readiness_prompt(data):
    infra = sanitize_input(data.get('infra', ''))
    ai_experience = sanitize_input(data.get('aiExperience', ''))
    data_quality = sanitize_input(data.get('dataQuality', ''))
    current_tools = sanitize_input(data.get('currentTools', ''))
    bias_mitigation = sanitize_input(data.get('biasMitigation', ''))
    return f"""
    Evaluate organizational readiness for AI adoption with a 5-level maturity model (1=Initial, 5=Transformational):
    - Infrastructure: {infra}
    - AI Experience: {ai_experience}
    - Data Quality: {data_quality}
    - Current Tools: {current_tools}
    - Bias Mitigation: {bias_mitigation}
    Provide scores (1-5) for each factor, benchmarked against industry standards.
    Include an ethics assessment for bias, fairness, and transparency based on NIST AI Risk Management Framework.
    Return JSON with scores, benchmarks, and ethics recommendations.
    """

def get_roadmap_prompt(data):
    ai_goals = sanitize_input(data.get('aiGoals', ''))
    current_tools = sanitize_input(data.get('currentTools', ''))
    budget = sanitize_input(data.get('budget', ''))
    return f"""
    Generate a 6-12 month AI implementation roadmap based on:
    - AI Goals: {ai_goals}
    - Current Tools: {current_tools}
    - Budget: {budget}
    Include phased timelines, milestones, ROI estimates, and workflow integration suggestions for tools like Jira, Slack, or CRM.
    Return JSON with phases, timelines, ROI, and integrations.
    """

def generate_value_prop(data):
    industry = sanitize_input(data.get('industry', ''))
    ai_goals = sanitize_input(data.get('aiGoals', ''))
    return f"""
    Generate a concise value proposition for an AI initiative based on:
    - Industry: {industry}
    - AI Goals: {ai_goals}
    Return a single, human-readable sentence with AI-related terminology, suitable for the given industry.
    """

def generate_swot(data):
    industry = sanitize_input(data.get('industry', ''))
    infra = sanitize_input(data.get('infra', ''))
    ai_experience = sanitize_input(data.get('aiExperience', ''))
    return f"""
    Generate a SWOT analysis based on:
    - Industry: {industry}
    - Infrastructure: {infra}
    - AI Experience: {ai_experience}
    Return JSON with four sections: Strengths, Weaknesses, Opportunities, Threats, each containing at least two context-aware items.
    """

def generate_bmc(data):
    ai_goals = sanitize_input(data.get('aiGoals', ''))
    infra = sanitize_input(data.get('infra', ''))
    return f"""
    Generate a Business Model Canvas with 9 blocks based on:
    - AI Goals: {ai_goals}
    - Infrastructure: {infra}
    Return JSON with all 9 blocks filled with context-specific text.
    """

def generate_lean_canvas(data):
    problem = sanitize_input(data.get('problem', ''))
    ai_goals = sanitize_input(data.get('aiGoals', ''))
    return f"""
    Generate a Lean Canvas with 9 blocks based on:
    - Problem: {problem}
    - AI Goals: {ai_goals}
    Return JSON with all 9 blocks, focusing on problem, solution, and unique value proposition.
    """

def generate_porters_analysis(data):
    industry = sanitize_input(data.get('industry', ''))
    return f"""
    Generate a Porter's Five Forces analysis for:
    - Industry: {industry}
    Return JSON with five categories (Buyer Power, Supplier Power, Competitive Rivalry, Threat of Substitution, Threat of New Entry), each with a strength rating and short analysis.
    """

def generate_kpi_suggestions(data):
    ai_goals = sanitize_input(data.get('aiGoals', ''))
    industry = sanitize_input(data.get('industry', ''))
    return f"""
    Generate KPI suggestions based on:
    - AI Goals: {ai_goals}
    - Industry: {industry}
    Return JSON with at least three structured, industry-relevant KPIs.
    """

def generate_ai_use_case_ideas(data):
    industry = sanitize_input(data.get('industry', ''))
    ai_goals = sanitize_input(data.get('aiGoals', ''))
    return f"""
    Generate AI use case ideas based on:
    - Industry: {industry}
    - AI Goals: {ai_goals}
    Return JSON with at least three structured, industry-relevant use cases.
    """

def generate_risk_factors(data):
    industry = sanitize_input(data.get('industry', ''))
    infra = sanitize_input(data.get('infra', ''))
    return f"""
    Generate risk factors for AI adoption based on:
    - Industry: {industry}
    - Infrastructure: {infra}
    Return JSON with at least three structured risk factors with mitigation suggestions.
    """

def generate_execution_timeline(data):
    ai_goals = sanitize_input(data.get('aiGoals', ''))
    budget = sanitize_input(data.get('budget', ''))
    return f"""
    Generate an execution timeline for AI implementation based on:
    - AI Goals: {ai_goals}
    - Budget: {budget}
    Return JSON with phased timelines and milestones for a 6-12 month period.
    """

def generate_customer_segments(data):
    industry = sanitize_input(data.get('industry', ''))
    ai_goals = sanitize_input(data.get('aiGoals', ''))
    return f"""
    Generate customer segments for AI initiative based on:
    - Industry: {industry}
    - AI Goals: {ai_goals}
    Return JSON with at least three structured customer segments.
    """

def generate_revenue_models(data):
    industry = sanitize_input(data.get('industry', ''))
    ai_goals = sanitize_input(data.get('aiGoals', ''))
    return f"""
    Generate revenue models for AI initiative based on:
    - Industry: {industry}
    - AI Goals: {ai_goals}
    Return JSON with at least three structured revenue models.
    """

def generate_differentiators(data):
    industry = sanitize_input(data.get('industry', ''))
    ai_goals = sanitize_input(data.get('aiGoals', ''))
    return f"""
    Generate differentiators for AI initiative based on:
    - Industry: {industry}
    - AI Goals: {ai_goals}
    Return JSON with at least three structured differentiators.
    """

def generate_data_strategy(data):
    data_quality = sanitize_input(data.get('dataQuality', ''))
    industry = sanitize_input(data.get('industry', ''))
    return f"""
    Generate a data strategy for AI adoption based on:
    - Data Quality: {data_quality}
    - Industry: {industry}
    Return JSON with a structured data strategy outline.
    """

def generate_market_trends_summary(data):
    industry = sanitize_input(data.get('industry', ''))
    ai_goals = sanitize_input(data.get('aiGoals', ''))
    return f"""
    Generate a market trends summary for AI adoption based on:
    - Industry: {industry}
    - AI Goals: {ai_goals}
    Return JSON with a structured summary of market trends.
    """

def generate_product_strategy(data):
    industry = sanitize_input(data.get('industry', ''))
    ai_goals = sanitize_input(data.get('aiGoals', ''))
    return f"""
    Generate a product strategy for AI adoption based on:
    - Industry: {industry}
    - AI Goals: {ai_goals}
    Return JSON with a structured product strategy outline.
    """

def generate_go_to_market_plan(data):
    industry = sanitize_input(data.get('industry', ''))
    ai_goals = sanitize_input(data.get('aiGoals', ''))
    return f"""
    Generate a go-to-market plan for AI adoption based on:
    - Industry: {industry}
    - AI Goals: {ai_goals}
    Return JSON with a structured go-to-market plan.
    """

def generate_budget_allocation_recommendation(data):
    budget = sanitize_input(data.get('budget', ''))
    industry = sanitize_input(data.get('industry', ''))
    return f"""
    Generate a budget allocation recommendation for AI adoption based on:
    - Budget: {budget}
    - Industry: {industry}
    Return JSON with a structured budget allocation recommendation.
    """

def generate_organizational_readiness_score(data):
    infra = sanitize_input(data.get('infra', ''))
    ai_experience = sanitize_input(data.get('aiExperience', ''))
    data_quality = sanitize_input(data.get('dataQuality', ''))
    return f"""
    Generate an organizational readiness score for AI adoption based on:
    - Infrastructure: {infra}
    - AI Experience: {ai_experience}
    - Data Quality: {data_quality}
    Return JSON with a structured readiness score and explanation.
    """

def generate_change_management_plan(data):
    industry = sanitize_input(data.get('industry', ''))
    ai_goals = sanitize_input(data.get('aiGoals', ''))
    return f"""
    Generate a change management plan for AI adoption based on:
    - Industry: {industry}
    - AI Goals: {ai_goals}
    Return JSON with a structured change management plan.
    """

def generate_governance_policy_recommendations(data):
    industry = sanitize_input(data.get('industry', ''))
    bias_mitigation = sanitize_input(data.get('biasMitigation', ''))
    return f"""
    Generate governance policy recommendations for AI adoption based on:
    - Industry: {industry}
    - Bias Mitigation: {bias_mitigation}
    Return JSON with structured governance policy recommendations.
    """
