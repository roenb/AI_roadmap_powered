import os
import re

# --- CONFIGURATION ---
# Path to your NEW system's docker-compose file
TARGET_COMPOSE = r"/Users/roenbranham/Documents/GitHub/AI_roadmap_new/deploysmart_ai/docker-compose.yml"

def log(msg):
    print(f"[CONFLICT-FIX] {msg}")

def fix_remaining_conflicts():
    if not os.path.exists(TARGET_COMPOSE):
        log(f"Error: Cannot find file at {TARGET_COMPOSE}")
        return

    with open(TARGET_COMPOSE, 'r') as f:
        content = f.read()

    # 1. Fix Ollama Port Conflict (11434 -> 11444)
    # We change the HOST port (left side) but keep CONTAINER port (right side)
    if "11434:11434" in content:
        content = content.replace("11434:11434", "11444:11434")
        log("Fixed AI Port: Moved 11434 -> 11444")

    # 2. Fix Frontend Dev Port Conflict (3041 -> 3051)
    if "3041:3041" in content:
        content = content.replace("3041:3041", "3051:3041")
        log("Fixed Dev Port: Moved 3041 -> 3051")
        
    # 3. Fix any lingering 8001 conflicts (if applicable)
    if "8001:8001" in content:
        content = content.replace("8001:8001", "8011:8001")
        log("Fixed Secondary API Port: Moved 8001 -> 8011")

    with open(TARGET_COMPOSE, 'w') as f:
        f.write(content)
    log("docker-compose.yml updated successfully.")

if __name__ == "__main__":
    print("--- FIXING PORT CONFLICTS ---")
    fix_remaining_conflicts()
    print("--- FIX COMPLETE ---")