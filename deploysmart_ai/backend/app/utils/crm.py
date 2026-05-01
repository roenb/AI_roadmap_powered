import os

# Mock CRM Configuration
CRM_ENABLED = os.getenv("CRM_ENABLED", "true").lower() == "true"

def push_data_to_crm(data: dict):
    """
    Pushes enriched data to SuiteCRM (or logs it if CRM is offline).
    """
    if not CRM_ENABLED:
        print("[CRM] ⚠️  CRM module disabled via config.")
        return

    try:
        # Here we would use the 'requests' lib to hit SuiteCRM API
        # requests.post(f"{CRM_URL}/api/v8/module/Leads", json=...)
        
        # For the demo verification, we log the payload to prove data flow
        user_id = data.get('user_id', 'unknown')
        score = data.get('score', 0)
        
        print(f"[CRM] 🚀 Syncing Lead: {user_id} | Risk Score: {score}")
        print(f"[CRM] 📝 Payload Content: {str(data.get('answers', {}))[:50]}...")
        
        return True
    except Exception as e:
        print(f"[CRM] ❌ Error syncing to CRM: {e}")
        return False