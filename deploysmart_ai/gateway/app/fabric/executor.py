import logging
from typing import Dict, Any

# --- FIX: Define the variable locally to break the circular import loop ---
# This serves as the single source of truth for the admin_fabric route.
EXECUTION_LOGS = []

# --- FIX: Update imports to use the full 'gateway.app' path ---
from gateway.app.services.ltv_forecaster import forecast_ltv
from gateway.app.services.pricing_experiments import experimental_price
from gateway.app.services.churn_predictor import predict_churn
from gateway.app.services.ai_allowance import calculate_allowance

# Configure structured logger for production audit trails
logger = logging.getLogger(__name__)

async def execute_pipeline(pipeline: str, context: Dict[str, Any]) -> Dict[str, Any]:
    """
    Executes the financial and AI allowance pipeline with integrated 
    logging for the Gateway Admin Dashboard.
    """
    try:
        persona = context.get("persona", {})
        # Ensure confidence is clamped between 0 and 1
        confidence = max(0.0, min(1.0, persona.get("confidence", 0.5)))

        base_price = context.get("base_price", 1.0)
        variant = context.get("experiment", "CONTROL")

        # 1. Price Experimentation
        price = experimental_price(base_price, persona, variant)
        
        # 2. Churn Prediction
        churn = predict_churn(
            persona, 
            context.get("cohort_decay", {}), 
            context.get("touches", [])
        )
        
        # 3. LTV Forecasting
        ltv = forecast_ltv(price, churn)

        # 4. AI Allowance Calculation
        allowance = calculate_allowance(confidence, churn)

        # Update Context with results
        results = {
            "price": round(price, 2),
            "churn_risk": round(churn, 4),
            "ltv": round(ltv, 2),
            "ai_allowance": allowance
        }
        context.update(results)

        # Log to Gateway Execution Logs for Admin visibility
        execution_entry = {
            "pipeline": pipeline,
            "persona_id": persona.get("id", "anonymous"),
            "results": results,
            "timestamp": context.get("timestamp")
        }
        
        # Access the local global variable safely
        EXECUTION_LOGS.append(execution_entry)
        
        # Keep logs manageable in memory
        if len(EXECUTION_LOGS) > 1000:
            EXECUTION_LOGS.pop(0)

        logger.info(f"Pipeline {pipeline} executed successfully for persona {persona.get('id')}")

        return {
            "pipeline": pipeline,
            "context": context
        }

    except Exception as e:
        logger.error(f"Pipeline execution failed: {str(e)}", exc_info=True)
        # Fail-safe context update
        context.update({"error": str(e), "status": "failed"})
        return {
            "pipeline": pipeline,
            "context": context
        }