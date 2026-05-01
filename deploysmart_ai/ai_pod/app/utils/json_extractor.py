import re
import json
from typing import Any, Dict, List # Importing unused types for consistency, removed in final output for cleanliness

def extract_json_from_text(text: str) -> str:
    """
    Extracts a JSON object string from text, handling markdown code blocks and loose JSON,
    and aggressively recovers content even if the opening brace/bracket is missing from 
    the very start of the LLM output.
    """
    
    # Clean up the text by replacing control characters that break JSON parsing (reused from sanitize.py)
    CONTROL_CHARS = re.compile(r"[\x00-\x08\x0B\x0C\x0E-\x1F]")
    text = CONTROL_CHARS.sub(" ", text)

    # 1. Try to extract from a markdown code block first
    # Pattern to find a JSON object enclosed in a markdown code block
    json_codeblock_pattern = re.compile(r"```json\s*(.*?)\s*```", re.DOTALL)
    match = json_codeblock_pattern.search(text)
    if match:
        json_content = match.group(1).strip()
        # Clean up any potential markdown comments within the block
        json_content = re.sub(r"", "", json_content)
        return json_content

    # 2. Aggressively find the JSON-like object by searching from the first opener to the last closer.
    
    # Find the earliest starting brace/bracket
    first_brace = text.find("{")
    first_bracket = text.find("[")
    first_char_idx = min(
        (idx for idx in [first_brace, first_bracket] if idx != -1),
        default=-1
    )
    
    # Find the latest closing brace/bracket
    last_brace = text.rfind("}")
    last_bracket = text.rfind("]")
    last_char_idx = max(
        (idx for idx in [last_brace, last_bracket] if idx != -1),
        default=-1
    )

    # CRITICAL FIX: If we find a valid start and end point, extract everything between them.
    if first_char_idx != -1 and last_char_idx != -1 and first_char_idx < last_char_idx:
        # Extract the content from the earliest start to the latest end.
        extracted_content = text[first_char_idx : last_char_idx + 1]

        # 3. Final sanity check: If it looks like JSON, return it for downstream parsing/cleaning.
        try:
            # Simple check to see if we recovered valid JSON
            json.loads(extracted_content)
            return extracted_content.strip()
        except json.JSONDecodeError:
            # If it's malformed but we isolated a large block, return the isolated block.
            return extracted_content.strip()

    # If all extraction and recovery attempts fail, return an empty string.
    return ""