import requests
from typing import Optional
from ..utils.logging import logger

# Geo-IP lookup utility using a public service
# NOTE: ipapi.co does not require an IP in the URL when calling from the server (it uses the server's external IP)
GEO_IP_URL = 'https://ipapi.co/json/'

async def fetch_country_from_ip(ip_address: Optional[str]) -> str:
    """Fetches the country code for a given IP address.
    Defaults to 'US' on private, local, or lookup failure.
    """
    if not ip_address or ip_address in ['127.0.0.1', '::1', 'unknown']:
        return 'US'

    # Use the specific IP address for lookup if provided
    url = f'https://ipapi.co/{ip_address}/json/'
    
    try:
        # CRITICAL: Synchronous blocking call inside async function.
        response = requests.get(url, timeout=1)
        response.raise_for_status()
        data = response.json()
        
        country_code = data.get('country_code', 'US').upper()
        
        if country_code in ['XX', 'ZZ']:
            return 'US'
            
        return country_code
        
    except requests.exceptions.RequestException as e:
        logger.warning("geoip_lookup_failed", extra={
            "error": str(e), 
            "ip": ip_address
        })
        return 'US'
    except Exception as e:
        logger.error("geoip_lookup_general_error", extra={
            "error": str(e), 
            "ip": ip_address
        })
        return 'US'
