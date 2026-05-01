def build_manifest(pipeline: str, context: dict, result: dict):
    return {
        "pipeline": pipeline,
        "attribution_id": context.get("attribution_id"),
        "persona": context.get("persona"),
        "confidence": context.get("persona", {}).get("confidence"),
        "experiment": context.get("experiment"),
        "timestamp": context.get("timestamp"),
        "result": result
    }
