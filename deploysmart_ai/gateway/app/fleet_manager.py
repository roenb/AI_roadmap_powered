import docker
import time
import random
from fastapi import HTTPException
from .config import settings

client = docker.from_env()

class FleetManager:
    """
    Enhanced Fleet Manager with Dev Mode support.
    """
    @staticmethod
    def get_or_create_pod(user_id: int, user_tier: str) -> dict:
        container_name = f"pod-user-{user_id}"
        
        # 1. Check Existing
        try:
            container = client.containers.get(container_name)
            if container.status == 'running':
                return FleetManager._format_pod_info(container)
            else:
                container.start()
                return {"status": "warming"}
        except docker.errors.NotFound:
            pass

        # 2. Spawn (Dev Mode skips Warm Pool for simplicity if needed)
        return FleetManager._spawn_pod(container_name, user_id, user_tier)

    @staticmethod
    def _spawn_pod(name, user_id, tier):
        try:
            print(f"[FleetManager] Spawning {name} (DevMode={settings.DEV_MODE})...")
            
            # Dev Mode: Map container port to random host port for direct access capability
            ports = {'8000/tcp': None} if settings.DEV_MODE else None
            
            env_vars = {
                "USER_ID": str(user_id),
                "TIER": tier,
                "BACK_PROPAGATION_ENABLED": "true"
            }

            container = client.containers.run(
                settings.POD_IMAGE,
                name=name,
                detach=True,
                network=settings.DOCKER_NETWORK if not settings.DEV_MODE else None,
                ports=ports,
                environment=env_vars,
                mem_limit="512m"
            )
            
            return {"status": "provisioning", "container_id": container.id}
            
        except Exception as e:
            print(f"Spawn Error: {e}")
            raise HTTPException(status_code=500, detail=f"Pod Spawn Failed: {e}")

    @staticmethod
    def _format_pod_info(container):
        # In Dev Mode (Bridge), we might need the Gateway to talk to the container IP
        # or if running locally, use localhost + mapped port.
        # For this architecture, we assume Gateway & Pods communicate via Docker network IPs.
        ip = container.attrs['NetworkSettings']['IPAddress']
        if settings.DEV_MODE and not ip:
             # Fallback for bridge mode sometimes hiding IP in main attr
             ip = container.attrs['NetworkSettings']['Networks']['bridge']['IPAddress']
        return {"status": "ready", "ip": ip}
