def record_touch(context: dict, source: str, metadata: dict = None):
    touches = context.get("touches", [])
    touches.append({
        "source": source,
        "metadata": metadata or {}
    })
    context["touches"] = touches
    return context
