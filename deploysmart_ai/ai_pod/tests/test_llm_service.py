from app.utils.llm_service import llm_calls_total, llm_failures_total # FIX: Import from actual definition source

def test_llm_metrics():
    # It's good practice to reset metrics before testing, though Prometheus
    # Counters typically only increase. We'll rely on the existing increment logic.
    
    llm_calls_total.inc()
    assert llm_calls_total._value.get() == 1
    
    llm_failures_total.inc()
    # FIX: Assertion should check llm_failures_total
    assert llm_failures_total._value.get() == 1
    
    # Reset for future tests (optional, but good practice if tests are run sequentially)
    # Note: Prometheus counters are hard to reset, but if you're using a test library, 
    # you might use a fixture to mock or isolate them. For this snippet, we stick to increments.