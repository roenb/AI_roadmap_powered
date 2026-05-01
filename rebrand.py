import os
import re

# --- CONFIGURATION ---
TARGET_DIR = r"/Users/roenbranham/Documents/GitHub/AI_roadmap_new/deploysmart_ai/"

# We will shift all external ports by this amount to avoid conflict
# Example: Port 3000 becomes 3010
PORT_OFFSET = 10 

# Rename containers to avoid "Name already in use" errors
OLD_PREFIX = "iaiso-v5"
NEW_PREFIX = "roadmap"

def log(msg):
    print(f"[REBRAND] {msg}")

def update_docker_compose():
    compose_path = os.path.join(TARGET_DIR, "docker-compose.yml")
    if not os.path.exists(compose_path):
        log(f"Error: Could not find {compose_path}")
        return

    with open(compose_path, 'r') as f:
        content = f.read()

    # 1. Rename Containers
    # Regex looks for container_name: iaiso-v5-something
    content = re.sub(rf"container_name:\s*{OLD_PREFIX}-", f"container_name: {NEW_PREFIX}-", content)
    log(f"Renamed containers from '{OLD_PREFIX}-*' to '{NEW_PREFIX}-*'")

    # 2. Shift Ports
    # We look for specific known ports to shift safely
    # Map: Old_Port -> New_Port
    port_map = {
        "3000": str(3000 + PORT_OFFSET),  # Frontend
        "8000": str(8000 + PORT_OFFSET),  # Gateway
        "5000": str(5000 + PORT_OFFSET),  # AI Pod
        "6379": str(6379 + PORT_OFFSET),  # Redis
        "5432": str(5432 + PORT_OFFSET),  # Postgres (if exposed)
    }

    for old_port, new_port in port_map.items():
        # Regex finds "8000:8000" and replaces only the LEFT side (Host side)
        # We leave the right side (Container side) alone.
        # Pattern: " 8000:8000" -> " 8010:8000"
        pattern = rf'(\s+)"?{old_port}:{old_port}"?'
        replacement = rf'\1"{new_port}:{old_port}"'
        
        if re.search(pattern, content):
            content = re.sub(pattern, replacement, content)
            log(f"Shifted Host Port: {old_port} -> {new_port}")

    with open(compose_path, 'w') as f:
        f.write(content)
    log("Updated docker-compose.yml")

def update_frontend_env():
    # The frontend needs to know the NEW Gateway URL (Port 8010)
    env_path = os.path.join(TARGET_DIR, "frontend/.env.local")
    
    # If .env.local doesn't exist, try .env
    if not os.path.exists(env_path):
        env_path = os.path.join(TARGET_DIR, "frontend/.env")

    if os.path.exists(env_path):
        with open(env_path, 'r') as f:
            content = f.read()
        
        # Update API Base URL
        # Logic: Find localhost:8000 and change to localhost:8010
        old_api = "localhost:8000"
        new_api = f"localhost:{8000 + PORT_OFFSET}"
        
        if old_api in content:
            content = content.replace(old_api, new_api)
            with open(env_path, 'w') as f:
                f.write(content)
            log(f"Updated Frontend .env to point to API at {new_api}")
        else:
            log("Warning: Could not find 'localhost:8000' in frontend .env to update.")
    else:
        # Create a new .env.local if none exists
        new_api_port = 8000 + PORT_OFFSET
        log("Creating new frontend/.env.local...")
        with open(os.path.join(TARGET_DIR, "frontend/.env.local"), 'w') as f:
            f.write(f"NEXT_PUBLIC_API_URL=http://localhost:{new_api_port}\n")

if __name__ == "__main__":
    print(f"--- REBRANDING SYSTEM IN: {TARGET_DIR} ---")
    update_docker_compose()
    update_frontend_env()
    print("--- REBRAND COMPLETE ---")
    print(f"1. cd {TARGET_DIR}")
    print("2. docker-compose up --build -d")
    print(f"3. Access New System at: http://localhost:{3000 + PORT_OFFSET}")