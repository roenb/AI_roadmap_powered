from app.utils.prompts import sanitize_input, get_readiness_prompt, get_roadmap_prompt, generate_value_prop, generate_swot, generate_bmc, generate_lean_canvas, generate_porters_analysis, generate_kpi_suggestions, generate_ai_use_case_ideas, generate_risk_factors, generate_execution_timeline, generate_customer_segments, generate_revenue_models, generate_differentiators, generate_data_strategy, generate_market_trends_summary, generate_product_strategy, generate_go_to_market_plan, generate_budget_allocation_recommendation, generate_organizational_readiness_score, generate_change_management_plan, generate_governance_policy_recommendations

def test_prompt_sanitization():
    assert sanitize_input('<script>') == '&lt;script&gt;'
    assert 'DROP TABLE' not in sanitize_input('DROP TABLE users;')

def test_readiness_prompt():
    data = {'infra': 'cloud', 'aiExperience': 'basic', 'dataQuality': 'structured', 'currentTools': 'Jira', 'biasMitigation': 'policies'}
    prompt = get_readiness_prompt(data)
    assert 'cloud' in prompt
    assert 'ethics assessment' in prompt

def test_roadmap_prompt():
    data = {'aiGoals': 'automation', 'currentTools': 'Jira', 'budget': '100k'}
    prompt = get_roadmap_prompt(data)
    assert 'workflow integration' in prompt
    assert 'ROI estimates' in prompt

def test_value_prop_prompt():
    data = {'industry': 'healthcare', 'aiGoals': 'patient diagnostics'}
    prompt = generate_value_prop(data)
    assert 'healthcare' in prompt
    assert 'patient diagnostics' in prompt

def test_swot_prompt():
    data = {'industry': 'healthcare', 'infra': 'cloud', 'aiExperience': 'basic'}
    prompt = generate_swot(data)
    assert 'Strengths' in prompt
    assert 'healthcare' in prompt

def test_bmc_prompt():
    data = {'aiGoals': 'automation', 'infra': 'cloud'}
    prompt = generate_bmc(data)
    assert '9 blocks' in prompt

def test_lean_canvas_prompt():
    data = {'problem': 'inefficiency', 'aiGoals': 'automation'}
    prompt = generate_lean_canvas(data)
    assert 'problem' in prompt
    assert 'solution' in prompt

def test_porters_analysis_prompt():
    data = {'industry': 'retail'}
    prompt = generate_porters_analysis(data)
    assert 'Buyer Power' in prompt
    assert 'retail' in prompt

def test_kpi_suggestions_prompt():
    data = {'aiGoals': 'automation', 'industry': 'manufacturing'}
    prompt = generate_kpi_suggestions(data)
    assert 'KPI suggestions' in prompt
    assert 'manufacturing' in prompt

def test_ai_use_case_ideas_prompt():
    data = {'industry': 'healthcare', 'aiGoals': 'diagnostics'}
    prompt = generate_ai_use_case_ideas(data)
    assert 'use case ideas' in prompt
    assert 'healthcare' in prompt

def test_risk_factors_prompt():
    data = {'industry': 'finance', 'infra': 'on-premise'}
    prompt = generate_risk_factors(data)
    assert 'risk factors' in prompt
    assert 'finance' in prompt

def test_execution_timeline_prompt():
    data = {'aiGoals': 'automation', 'budget': '100k'}
    prompt = generate_execution_timeline(data)
    assert 'timeline' in prompt
    assert '6-12 month' in prompt

def test_customer_segments_prompt():
    data = {'industry': 'retail', 'aiGoals': 'personalization'}
    prompt = generate_customer_segments(data)
    assert 'customer segments' in prompt
    assert 'retail' in prompt

def test_revenue_models_prompt():
    data = {'industry': 'saas', 'aiGoals': 'subscription'}
    prompt = generate_revenue_models(data)
    assert 'revenue models' in prompt
    assert 'saas' in prompt

def test_differentiators_prompt():
    data = {'industry': 'healthcare', 'aiGoals': 'diagnostics'}
    prompt = generate_differentiators(data)
    assert 'differentiators' in prompt
    assert 'healthcare' in prompt

def test_data_strategy_prompt():
    data = {'dataQuality': 'structured', 'industry': 'finance'}
    prompt = generate_data_strategy(data)
    assert 'data strategy' in prompt
    assert 'finance' in prompt

def test_market_trends_summary_prompt():
    data = {'industry': 'retail', 'aiGoals': 'personalization'}
    prompt = generate_market_trends_summary(data)
    assert 'market trends' in prompt
    assert 'retail' in prompt

def test_product_strategy_prompt():
    data = {'industry': 'saas', 'aiGoals': 'automation'}
    prompt = generate_product_strategy(data)
    assert 'product strategy' in prompt
    assert 'saas' in prompt

def test_go_to_market_plan_prompt():
    data = {'industry': 'healthcare', 'aiGoals': 'diagnostics'}
    prompt = generate_go_to_market_plan(data)
    assert 'go-to-market plan' in prompt
    assert 'healthcare' in prompt

def test_budget_allocation_recommendation_prompt():
    data = {'budget': '100k', 'industry': 'manufacturing'}
    prompt = generate_budget_allocation_recommendation(data)
    assert 'budget allocation' in prompt
    assert 'manufacturing' in prompt

def test_organizational_readiness_score_prompt():
    data = {'infra': 'cloud', 'aiExperience': 'basic', 'dataQuality': 'structured'}
    prompt = generate_organizational_readiness_score(data)
    assert 'readiness score' in prompt
    assert 'cloud' in prompt

def test_change_management_plan_prompt():
    data = {'industry': 'finance', 'aiGoals': 'risk assessment'}
    prompt = generate_change_management_plan(data)
    assert 'change management plan' in prompt
    assert 'finance' in prompt

def test_governance_policy_recommendations_prompt():
    data = {'industry': 'healthcare', 'biasMitigation': 'policies'}
    prompt = generate_governance_policy_recommendations(data)
    assert 'governance policy' in prompt
    assert 'healthcare' in prompt
