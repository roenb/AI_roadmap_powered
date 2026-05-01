import json
import os
from sqlalchemy.orm import Session
from ..models import User, SubscriptionTier

# Load Manifest
MANIFEST_PATH = os.path.join(os.path.dirname(__file__), "../manifests/datafabric_pipelines.json")

try:
    with open(MANIFEST_PATH, 'r') as f:
        PIPELINES = json.load(f)
except FileNotFoundError:
    PIPELINES = {"pipelines": []}
    print("WARNING: DataFabric Manifest not found. CRM integration will be dormant.")

def trigger_pipeline(db: Session, user: User, event_type: str, context: dict = {}):
    """
    Router that matches events to Data Fabric pipelines and executes the handoff.
    """
    for pipe in PIPELINES.get("pipelines", []):
        if pipe["trigger_event"] == event_type:
            execute_handoff(user, pipe, context)

def execute_handoff(user: User, pipeline: dict, context: dict):
    """
    Mock implementation of the Data Fabric push.
    In production, this would use a message queue (Kafka/RabbitMQ) or direct API call.
    """
    payload = {
        "pipeline_id": pipeline["id"],
        "target": pipeline["target_system"],
        "user_id": user.id,
        "timestamp": "NOW",
        "data": {}
    }
    
    # Dynamic Mapping
    mapping = pipeline.get("data_mapping", {})
    if "user.email" in str(mapping.values()):
        payload["data"]["email"] = user.email
    if "user.company_name" in str(mapping.values()) and user.company:
        payload["data"]["company"] = user.company.name
        
    print(f"[DataFabric] Executing Pipeline {pipeline['id']} -> {pipeline['target_system']}: {payload}")
    
    # Here is where we would actually call the CRM API
    # crm_client.post(payload)