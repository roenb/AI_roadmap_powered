from app.fabric.executor import execute_pipeline


async def run_forecast(context: dict):
    return await execute_pipeline("LLM_FORECAST_MASTER", context)
