import os
from pathlib import Path

# Base project directory
project_root = Path("deploysmart_ai")

# Directory structure
folders = [
    "frontend",
    "backend/app/routes",
    "backend/app/utils",
    "backend/app/models",
    "nginx",
    "scripts",
]

# File templates
files = {
    "docker-compose.yml": """
version: "3.8"
services:
  frontend:
    build: ./frontend
    ports:
      - "30443044"
  backend:
    build: ./backend
    ports:
      - "8000:8000"
  redis:
    image: redis:alpine
""",

    "frontend/Dockerfile": """
FROM node:18-alpine
WORKDIR /app
COPY package*.json ./
RUN npm install
COPY . .
EXPOSE 3044
CMD ["npm", "run", "dev"]
""",

    "frontend/package.json": """
{
  "name": "ai-roadmap-frontend",
  "version": "1.0.0",
  "scripts": {
    "dev": "next dev",
    "build": "next build",
    "start": "next start"
  },
  "dependencies": {
    "@chakra-ui/react": "^2.5.0",
    "@emotion/react": "^11.10.5",
    "@emotion/styled": "^11.10.5",
    "framer-motion": "^7.6.0",
    "next": "^13.4.10",
    "react": "^18.3.1",
    "react-dom": "^18.3.1"
  }
}
""",

    "backend/Dockerfile": """
FROM python:3.10-slim
WORKDIR /app
COPY . .
RUN pip install --no-cache-dir -r requirements.txt
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
""",

    "backend/requirements.txt": """
fastapi
uvicorn
redis
python-dotenv
aiofiles
boto3
weasyprint
""",

    "backend/app/main.py": """
from fastapi import FastAPI
from app.routes import auth, roadmap, checkup

app = FastAPI()

app.include_router(auth.router, prefix="/auth")
app.include_router(roadmap.router, prefix="/roadmap")
app.include_router(checkup.router, prefix="/checkup")
""",

    "backend/app/routes/__init__.py": "",
    "backend/app/routes/auth.py": "# Placeholder for auth routes",
    "backend/app/routes/roadmap.py": "# Placeholder for roadmap routes",
    "backend/app/routes/checkup.py": "# Placeholder for checkup routes",

    "scripts/run_linux.sh": """
#!/bin/bash
docker-compose up --build
""",

    "scripts/run_windows.bat": """
@echo off
docker-compose up --build
"""
}

# Create directories
for folder in folders:
    path = project_root / folder
    path.mkdir(parents=True, exist_ok=True)

# Write files
for rel_path, content in files.items():
    file_path = project_root / rel_path
    file_path.parent.mkdir(parents=True, exist_ok=True)
    with open(file_path, "w") as f:
        f.write(content.strip())

print(f"✅ Project created at: {project_root.resolve()}")
