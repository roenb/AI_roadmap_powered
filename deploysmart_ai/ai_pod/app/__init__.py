# package marker for backend.app

import logging
from fastapi import FastAPI
from .routes import story_generation

logging.basicConfig(level=logging.INFO)

app = FastAPI(
    title="AI Story Weaver Pod",
    version="4.1.0",
    description="High-speed LLM orchestration service for personalized story generation.",
)

# NOTE: story_generation.py is the file that contains the /ai-pod/generate-story route
app.include_router(story_generation.router)
