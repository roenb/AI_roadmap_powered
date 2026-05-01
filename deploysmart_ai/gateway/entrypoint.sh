#!/bin/bash
set -e

echo "🚀 Starting Gateway FastAPI server..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8002
