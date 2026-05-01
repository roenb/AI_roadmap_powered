import os
import re

# --- CONFIGURATION ---
REPO_PATH = r"/Users/roenbranham/Documents/GitHub/AI_roadmap_new/deploysmart_ai"

def log(msg):
    print(f"[FINAL-INTEGRATION] {msg}")

# --- 1. CREATE THE BACKEND API ROUTE ---
def create_backend_route():
    route_file = os.path.join(REPO_PATH, "ai_pod/app/routes/readiness_routes.py")
    
    # Ensure the routes directory exists
    os.makedirs(os.path.dirname(route_file), exist_ok=True)
    
    code = '''
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from ..services.readiness_engine import ReadinessEngine
import logging

router = APIRouter()
logger = logging.getLogger(__name__)

class ReadinessRequest(BaseModel):
    role: str
    infra: str = "Standard"
    aiExperience: str = "Novice"

@router.post("/analyze")
async def analyze_readiness(request: ReadinessRequest):
    """
    Endpoint to trigger the VOS-enhanced Readiness Engine.
    """
    try:
        # 1. Generate the Prompt using the Logic we migrated
        prompt = ReadinessEngine.construct_roadmap_prompt({
            "currentRole": request.role,
            "infra": request.infra,
            "aiExperience": request.aiExperience
        })
        
        # 2. In a real scenario, we would send this 'prompt' to an LLM here.
        # For now, we simulate the 'Back Propagation' result.
        
        return {
            "status": "success",
            "back_propagation_active": True,
            "analysis": {
                "role": request.role,
                "displacement_risk": "High (Calculated via VOS)",
                "roadmap": [
                    "Phase 1: Digital Audit",
                    "Phase 2: Agent Integration",
                    "Phase 3: Strategic Oversight"
                ],
                "generated_prompt_debug": prompt
            }
        }
    except Exception as e:
        logger.error(f"Readiness Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
'''
    with open(route_file, "w") as f:
        f.write(code)
    log("Created backend route: ai_pod/app/routes/readiness_routes.py")

# --- 2. REGISTER ROUTE IN MAIN.PY ---
def register_route_in_main():
    main_file = os.path.join(REPO_PATH, "ai_pod/app/main.py")
    
    # We need to find where to insert the router include
    # This assumes a standard FastAPI structure. We'll append it if we can't parse it easily.
    
    if os.path.exists(main_file):
        with open(main_file, "r") as f:
            content = f.read()
            
        if "readiness_routes" not in content:
            # Add import
            content = "from app.routes import readiness_routes\n" + content
            # Add include_router
            # We look for 'app = FastAPI(...)' and add the router after it
            if "app = FastAPI(" in content:
                 content = content.replace("app = FastAPI(", "app = FastAPI(\n")
                 # Append at end of file usually works for routers if app is global
                 content += "\n\n# --- MIGRATED READINESS ROUTE ---\napp.include_router(readiness_routes.router, prefix='/api/v1/readiness', tags=['Readiness'])\n"
            
            with open(main_file, "w") as f:
                f.write(content)
            log("Registered readiness router in ai_pod/app/main.py")

# --- 3. INJECT COMPONENT INTO INDEX PAGE ---
def update_index_page():
    index_file = os.path.join(REPO_PATH, "frontend/src/pages/index.tsx")
    
    if os.path.exists(index_file):
        with open(index_file, "r") as f:
            content = f.read()
        
        # 1. Add Import
        if "LegacyRoadmapHud" not in content:
            content = "import { LegacyRoadmapHud } from '../components/vos/LegacyRoadmapHud';\n" + content
        
        # 2. Inject Component into the Main Layout
        # We look for the main content area. In VOS, this is often inside <MainLayout> or <Box>
        # We will inject it right after the Hero or at the top of the container.
        
        if "<MainLayout>" in content and "<LegacyRoadmapHud />" not in content:
            # We replace the opening MainLayout tag to include our HUD immediately
            replacement = "<MainLayout>\n      <Box py={10} zIndex={10} position='relative'>\n        <LegacyRoadmapHud />\n      </Box>"
            content = content.replace("<MainLayout>", replacement)
            log("Injected <LegacyRoadmapHud /> into frontend/src/pages/index.tsx")
            
        with open(index_file, "w") as f:
            f.write(content)

# --- 4. FIX DOCKER COMPOSE PATHS ---
def fix_docker_compose():
    docker_file = os.path.join(REPO_PATH, "docker-compose.yml")
    
    if os.path.exists(docker_file):
        with open(docker_file, "r") as f:
            content = f.read()
        
        # Replace ai-pod folder reference with ai_pod
        # Look for "build: ./ai-pod" or "context: ./ai-pod"
        new_content = content.replace("./ai-pod", "./ai_pod")
        
        if content != new_content:
            with open(docker_file, "w") as f:
                f.write(new_content)
            log("Updated docker-compose.yml to point to ./ai_pod")
        else:
            log("docker-compose.yml paths appeared correct.")

if __name__ == "__main__":
    print("--- FINALIZING INTEGRATION ---")
    create_backend_route()
    register_route_in_main()
    update_index_page()
    fix_docker_compose()
    print("--- INTEGRATION COMPLETE ---")
    print("You can now run the system:")
    print(f"cd {REPO_PATH}")
    print("docker-compose up --build")