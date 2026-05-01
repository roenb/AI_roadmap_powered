#!/bin/sh
# IAIso_web_src/backend/entrypoint.sh
# This script ensures the Ollama server starts and becomes ready before launching FastAPI.

set -e

# NOTE: Ollama binary is usually installed to /usr/local/bin/ollama in Debian/Ubuntu based images.
OLLAMA_BIN="/usr/local/bin/ollama"
OLLAMA_SERVICE_HOST="http://127.0.0.1:11434"
MAX_RETRIES=60
DELAY=3

# Use the environment variable, falling back to a known base model if the env variable is unset or missing.
# We expect DEFAULT_MODEL_NAME to be set to 'llama3.2:1b' from docker-compose.yml.
MODEL_NAME="${DEFAULT_MODEL_NAME:-llama3:8b}"

# CRITICAL FIX: Override OLLAMA_HOST here to ensure binding to localhost only, avoiding 'cannot assign requested address' error.
export OLLAMA_HOST="127.0.0.1"

# --- 1. Start Ollama Server in the background ---
echo "🚀 Starting Ollama server in background using ${OLLAMA_BIN} (Binding to $OLLAMA_HOST)..."
# Run 'serve' in the background
${OLLAMA_BIN} serve &

# --- 2. Health Check Loop (Blocking) ---
echo "🔍 Waiting for Ollama server to become ready at ${OLLAMA_SERVICE_HOST}..."
OLLAMA_READY=0

for i in $(seq 1 $MAX_RETRIES); do
    # Use curl to check the Ollama /api/tags endpoint (or equivalent)
    if curl -s -o /dev/null -w "%{http_code}" "${OLLAMA_SERVICE_HOST}"/api/tags | grep -q "200"; then
        OLLAMA_READY=1
        echo "✅ Ollama is ready after $i attempts."
        break
    fi
    echo "⚠️ Ollama is not ready yet. Retrying... ($i/$MAX_RETRIES)"
    sleep $DELAY
done

if [ "$OLLAMA_READY" -eq 0 ]; then
    echo "❌ FATAL: Ollama failed to start after $MAX_RETRIES attempts. Check Ollama logs for details."
    exit 1
fi

# --- 3. Check for Model and Pull if Missing (Utilizes persistent volume) ---
# Check the Ollama list output for the required model name.
if ! ${OLLAMA_BIN} list | grep -q "$MODEL_NAME"; then
    echo "📦 Model $MODEL_NAME not found in persistent volume. Pulling now..."
    # The pull command relies on the Ollama server running in the background.
    if ! ${OLLAMA_BIN} pull "$MODEL_NAME"; then
        echo "❌ FATAL: Failed to pull model $MODEL_NAME. Check network and model availability."
        exit 1
    fi
    echo "✅ Model $MODEL_NAME successfully pulled."
else
    echo "✅ Model $MODEL_NAME found in persistent volume. Skipping pull."
fi

# --- 4. Launch FastAPI Server (Exec replaces current shell) ---
echo "🚀 Launching FastAPI Uvicorn server..."
# Using exec for clean PID management and signal handling
exec /usr/local/bin/uvicorn app.main:app --host 0.0.0.0 --port 8002 --reload