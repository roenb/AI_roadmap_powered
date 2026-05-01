import os
import json
from typing import Dict, Any, Optional

import boto3
from botocore.exceptions import ClientError
from redis.asyncio import Redis
from fastapi import HTTPException

from ..dependencies.redis_client import get_redis
from ..utils.logging import logger


# --- Configuration Loaded from Environment ---
# In AWS, these are fetched by IAM role attached to the task, not explicit credentials.
# AWS_REGION is auto-detected or set by the ECS task.

PRIVATE_MANIFESTS_BUCKET = os.getenv("PRIVATE_MANIFESTS_BUCKET", "smarttasks-manifests-private-2025")
MANIFEST_CACHE_TTL_SECONDS = int(os.getenv("MANIFEST_CACHE_TTL_SECONDS", "86400")) # 24 hours


def get_s3_client() -> boto3.client:
    """Initializes a regional S3 client, relying on IAM role for credentials."""
    # Boto3 client initialization relies on environment variables (AWS_REGION) or instance profile.
    # No hardcoded credentials used.
    try:
        return boto3.client("s3")
    except Exception as e:
        logger.error(f"Failed to initialize Boto3 S3 client: {e}")
        raise RuntimeError("AWS SDK initialization failed") from e


async def get_manifest_from_s3(manifest_key: str, s3_client: boto3.client) -> Dict[str, Any]:
    """Fetches a manifest file directly from the private S3 bucket."""
    logger.info(f"Fetching manifest from S3: {PRIVATE_MANIFESTS_BUCKET}/{manifest_key}")
    try:
        obj = s3_client.get_object(Bucket=PRIVATE_MANIFESTS_BUCKET, Key=manifest_key)
        manifest = json.loads(obj["Body"].read())
        return manifest
    except ClientError as e:
        if e.response["Error"]["Code"] == "NoSuchKey":
            logger.warning(f"Manifest not found in S3: {manifest_key}")
            raise HTTPException(status_code=404, detail="Pipeline manifest not found")
        logger.error(f"S3 ClientError reading manifest {manifest_key}: {e}")
        raise HTTPException(status_code=503, detail="S3 service error during manifest retrieval") from e
    except Exception as e:
        logger.error(f"Unexpected error reading manifest {manifest_key}: {e}")
        raise HTTPException(status_code=500, detail="Internal error during manifest processing") from e


async def get_manifest(manifest_id: str) -> Dict[str, Any]:
    """Retrieves a pipeline manifest, favoring Redis cache, falling back to S3."""
    redis_client = await get_redis()
    cache_key = f"manifest:{manifest_id}"
    s3_manifest_key = f"pipelines/{manifest_id}.json"

    # 1. Try Redis cache
    try:
        cached = await redis_client.get(cache_key)
        if cached:
            logger.debug(f"Manifest cache hit: {manifest_id}")
            return json.loads(cached)
    except Exception as e:
        # Log caching error but continue to S3
        logger.warning(f"Redis caching error for {manifest_id}: {e}")

    # 2. Fall back to private S3
    try:
        s3_client = get_s3_client()
        manifest = await get_manifest_from_s3(s3_manifest_key, s3_client)

        # 3. Cache for subsequent requests
        try:
            await redis_client.set(cache_key, json.dumps(manifest), ex=MANIFEST_CACHE_TTL_SECONDS)
            logger.info(f"Manifest {manifest_id} retrieved from S3 and cached for {MANIFEST_CACHE_TTL_SECONDS}s")
        except Exception as e:
            logger.error(f"Failed to write manifest {manifest_id} to Redis: {e}")

        return manifest

    except HTTPException:
        # Re-raise HTTP exceptions (404, 503, etc.)
        raise
    except Exception as e:
        logger.error(f"Fatal error retrieving manifest {manifest_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve pipeline manifest") from e
