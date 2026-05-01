import os
import json
import logging
import boto3
from typing import Dict, Any
from datetime import datetime

logger = logging.getLogger(__name__)

# CRITICAL: S3 Bucket name must be provided via environment variable.
# Access is secured via IAM Roles for Service Accounts (IRSA) in EKS, not hardcoded keys.
S3_BUCKET_NAME = os.getenv("S3_DATA_VAULT_BUCKET")

def get_s3_client():
    """Initializes and returns a boto3 S3 client."""
    if not S3_BUCKET_NAME:
        logger.critical("S3_DATA_VAULT_BUCKET environment variable is not set. Cannot save data.")
        return None
    
    try:
        # Boto3 automatically uses EKS IRSA credentials if available, falling back to ENV/EC2.
        return boto3.client("s3", region_name=os.getenv("AWS_REGION", "us-east-1"))
    except Exception as e:
        logger.error(f"Failed to initialize S3 client: {e}", exc_info=True)
        return None

async def save_to_vault(user_identifier: str, data_type: str, data: Dict[str, Any]) -> str:
    """Saves structured data (JSON) to the private, immutable S3 data vault with proper key structure."""
    s3_client = get_s3_client()
    if not s3_client:
        logger.error(f"Skipping archival for {data_type} due to missing S3 client.")
        return ""

    # Ensure user_identifier is safe for a path (e.g., replaces email symbols)
    safe_identifier = user_identifier.replace("@", "_at_").replace(".", "_dot_")
    
    # Use time and unique ID for key, partitioned by date (critical for Athena)
    now = datetime.utcnow()
    year = now.strftime("%Y")
    month = now.strftime("%m")
    day = now.strftime("%d")
    timestamp = now.isoformat()
    
    # Athena-optimized key structure: {data_type}/year=YYYY/month=MM/day=DD/{identifier}-{timestamp}.json
    key = f"{data_type}/year={year}/month={month}/day={day}/{safe_identifier}-{timestamp}.json"
    
    # Inject metadata into the data payload for audit/querying
    data_payload = {
        "__metadata": {
            "user_identifier": user_identifier,
            "archival_time_utc": timestamp,
            "data_type": data_type
        },
        "content": data
    }

    try:
        # All data must be encrypted at rest (AES256)
        s3_client.put_object(
            Bucket=S3_BUCKET_NAME,
            Key=key,
            Body=json.dumps(data_payload, indent=2),
            ContentType="application/json",
            ServerSideEncryption="AES256" # CRITICAL: Ensure S3 encryption is enforced.
        )
        s3_url = f"s3://{S3_BUCKET_NAME}/{key}"
        logger.info(f"Data saved to vault: {data_type} at {s3_url}")
        return s3_url
    except Exception as e:
        logger.error(f"Failed to save data to S3 vault at {key}: {e}", exc_info=True)
        return ""
