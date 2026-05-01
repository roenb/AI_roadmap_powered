# patch_schema.py

PATCH_SCHEMA = {
    "type": "object",
    "required": ["patch_id", "changes"],
    "properties": {
        "patch_id": {"type": "string"},
        "description": {"type": "string"},
        "created_at": {"type": "string"},
        "read_encoding": {"type": "string"},
        "changes": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["file", "language", "modification_type"],
                "properties": {
                    "file": {"type": "string"},
                    "language": {"type": "string"},
                    "modification_type": {
                        "type": "string",
                        "enum": ["create", "update"]
                    },
                    "old_code": {"type": "string"},
                    "new_code": {"type": "string"},
                    "json_path": {"type": "string"},
                    "yaml_path": {"type": "string"},
                    "new_value": {},
                },
                "additionalProperties": True
            }
        },
    },
    "additionalProperties": True
}
