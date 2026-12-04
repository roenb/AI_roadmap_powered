import os
import logging
from datetime import datetime, timedelta
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

# NOTE: In a production AWS/GCP environment, this service would fetch the certificate
# details from AWS Certificate Manager (ACM) or Google Secret Manager (GCS).

# In this Caddy-based setup, we mock reading the expiration date.

CERT_EXPIRY_THRESHOLD_DAYS = 7

def get_ssl_expiration_status(domain: Optional[str] = None) -> Dict[str, Any]:
    """
    Mocks reading the certificate expiration date for the primary domain.
    
    Args:
        domain: The domain to check (defaults to the primary app domain).
        
    Returns:
        A dictionary with status details.
    """
    domain = domain or os.getenv("PUBLIC_APP_DOMAIN", "app.yourdomain.com")
    
    # CRITICAL: Mock a fixed, secure expiration time 10 days from now for testing the alert logic
    mock_days_until_expiry = 10 
    
    # In a real environment, you would parse the actual certificate file created by Caddy
    # Example: cert_path = f"/etc/caddy/certs/{domain}.pem"
    
    # Calculate mock expiration date
    expiration_date = datetime.utcnow() + timedelta(days=mock_days_until_expiry)
    
    is_expiring_soon = mock_days_until_expiry <= CERT_EXPIRY_THRESHOLD_DAYS
    
    status = {
        "domain": domain,
        "expiration_date": expiration_date.isoformat(),
        "days_until_expiry": mock_days_until_expiry,
        "is_expiring_soon": is_expiring_soon
    }

    if mock_days_until_expiry <= 0:
        status["is_expiring_soon"] = True
        status["status"] = "CRITICAL - EXPIRED"
    elif is_expiring_soon:
        status["status"] = "WARNING - RENEWAL DUE"
    else:
        status["status"] = "OK - AUTO-RENEWAL ACTIVE"

    return status
