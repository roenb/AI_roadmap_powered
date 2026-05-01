#!/bin/bash
# shared_schemas_generator.sh
# This script creates a shared schemas directory structure and generates Pydantic model files
# based on inferred schemas from the provided source code snippets.
# It focuses on cross-service schemas like StoryGenerationContext (from gateway) and
# StorytellingResponse/StoryInputData (from ai_pod).
# Run this in your project root: bash shared_schemas_generator.sh
# It will create ./shared_schemas/ with the files.

# Set target directory
SHARED_DIR="./shared_schemas/iaiso_schemas"

# Create directory structure
mkdir -p "$SHARED_DIR"

# Create __init__.py (empty package marker)
touch "$SHARED_DIR/__init__.py"

# Generate user.py (for gateway schemas like StoryGenerationContext)
# Inferred fields from story_generation.py: user_id, occupation, severity_law, timeline_step_year, previous_survey_signals, raw_data_points
cat << EOF > "$SHARED_DIR/user.py"
# shared_schemas/iaiso_schemas/user.py
# Shared Pydantic models for user/gateway-related schemas
# Generated based on usage in ai_pod/app/routes/story_generation.py

from pydantic import BaseModel, UUID4
from typing import Optional, Dict, Any

class StoryGenerationContext(BaseModel):
    \"\"\"Input context from gateway for story generation.\"\"\"
    user_id: UUID4
    occupation: str
    severity_law: str  # e.g., 'high', 'medium', 'low'
    timeline_step_year: int  # e.g., 2026
    previous_survey_signals: Optional[Dict[str, Any]] = None  # Survey data dict
    raw_data_points: Optional[Dict[str, Any]] = None  # Raw input data
EOF

# Generate story.py (for ai_pod schemas like StorytellingResponse and StoryInputData)
# Inferred from story_generation.py: story_title, story_content, summary, key_themes, metadata for response
# StoryInputData as placeholder for potential input validation
cat << EOF > "$SHARED_DIR/story.py"
# shared_schemas/iaiso_schemas/story.py
# Shared Pydantic models for story/output-related schemas
# Generated based on usage in ai_pod/app/routes/story_generation.py

from pydantic import BaseModel
from typing import List, Dict, Any, Optional

class StoryInputData(BaseModel):
    \"\"\"Placeholder for story input data (extend as needed).\"\"\"\"
    title: Optional[str] = None
    theme: Optional[str] = None
    length: Optional[str] = "medium"  # e.g., 'short', 'medium', 'long'
    tone: Optional[str] = "inspirational"  # e.g., 'inspirational', 'cautionary'

class StorytellingResponse(BaseModel):
    \"\"\"Response model for generated story output.\"\"\"
    story_title: str
    story_content: str
    summary: Optional[str] = None
    key_themes: List[str] = []
    metadata: Dict[str, Any] = {}  # e.g., {'generated_at': timestamp, 'model': 'llama3.2'}
EOF

echo "Shared schemas generated successfully in $SHARED_DIR!"
echo "Files created:"
ls -l "$SHARED_DIR"