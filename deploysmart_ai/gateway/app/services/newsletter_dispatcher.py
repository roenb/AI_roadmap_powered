from app.fabric.executor import execute_pipeline


async def dispatch_newsletter(pipeline: str, user_context: dict):
    return await execute_pipeline(pipeline, user_context)
