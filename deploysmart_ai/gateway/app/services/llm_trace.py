TRACE_LOG = []

async def record_step(step, prompt, response):
    TRACE_LOG.append({
        "step": step,
        "prompt": prompt,
        "response": response
    })

async def get_trace():
    return TRACE_LOG