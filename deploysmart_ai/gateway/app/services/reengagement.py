from app.fabric.executor import execute_pipeline

async def trigger_reengagement(user_context: dict, reason: str):
    pipeline = "REENGAGEMENT_SURVEY" if reason == "DECAY" else "REENGAGEMENT_STORY"
    return await execute_pipeline(pipeline, user_context)
