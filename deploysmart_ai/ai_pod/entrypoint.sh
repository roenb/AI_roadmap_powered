#!/bin/bash
set -e

log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*"
}

log "🚀 Initializing deploysmart_ai AI Pod Environment..."
log "Debug: Current user: $(whoami)"
log "Debug: Current directory: $(pwd)"
log "Debug: Environment variables:"
env | grep -E "OLLAMA|PATH|HOME" || true

# 0. Cleanup
log "Step 0: Cleanup phase"
if command -v pkill >/dev/null; then
    log "Attempting to kill existing Ollama processes..."
    pkill -9 ollama 2>/dev/null || log "No Ollama processes to kill"
else
    log "⚠️ 'pkill' not found"
fi

log "Cleaning up PID directory..."
rm -rf /root/.ollama/pids/* 2>/dev/null || true
log "Cleanup complete"

# 1. Verify Ollama binary
log "Step 1: Verifying Ollama binary"
log "PATH: $PATH"
log "Searching for ollama..."

OLLAMA_BIN=$(which ollama 2>&1 || echo "")
log "which ollama result: $OLLAMA_BIN"

if [ -z "$OLLAMA_BIN" ] || [ ! -x "$OLLAMA_BIN" ]; then
    log "❌ FATAL: 'ollama' not found or not executable"
    log "Searching filesystem..."
    find /usr -name "ollama" -type f 2>/dev/null || true
    exit 1
fi

log "✅ Using Ollama at: $OLLAMA_BIN"
log "Ollama binary details:"
ls -lh "$OLLAMA_BIN"

# Skip file command if not available (DON'T LET IT CRASH THE SCRIPT)
if command -v file >/dev/null 2>&1; then
    file "$OLLAMA_BIN" || log "file command failed"
else
    log "⚠️ 'file' command not available, skipping binary analysis"
fi

log "Testing Ollama version..."
if ! $OLLAMA_BIN --version 2>&1; then
    log "❌ ERROR: Ollama version check failed!"
    ldd "$OLLAMA_BIN" || log "ldd check failed"
    exit 1
fi
log "✅ Ollama version check passed"

# 2. Check network
log "Step 2: Checking network configuration"
log "Network interfaces:"
ip addr show 2>/dev/null || ifconfig -a 2>/dev/null || log "Cannot display network"

log "Checking if port 11434 is already in use..."
if netstat -tlnp 2>/dev/null | grep -q ":11434" || ss -tlnp 2>/dev/null | grep -q ":11434"; then
    log "⚠️ WARNING: Port 11434 already in use!"
    netstat -tlnp 2>/dev/null | grep 11434 || ss -tlnp | grep 11434
else
    log "✅ Port 11434 is available"
fi

# 3. Start Ollama
log "Step 3: Starting Ollama service"
export OLLAMA_HOST=0.0.0.0:11434
export OLLAMA_ORIGINS="*"
export OLLAMA_DEBUG=1
log "OLLAMA_HOST: $OLLAMA_HOST"

# Create log directory
mkdir -p /var/log
log "Starting Ollama serve..."

# Start Ollama in background and capture PID
$OLLAMA_BIN serve > /var/log/ollama.log 2>&1 &
OLLAMA_PID=$!
log "Ollama started with PID: $OLLAMA_PID"

# Verify process started
sleep 3
if ! ps -p $OLLAMA_PID > /dev/null; then
    log "❌ CRITICAL: Ollama process died immediately!"
    log "Last 100 lines of log:"
    tail -n 100 /var/log/ollama.log 2>/dev/null || log "No log file"
    exit 1
fi
log "✅ Ollama process is running"

# 4. Wait for health - WITH DETAILED PROGRESS
log "Step 4: Waiting for Ollama to become healthy..."
MAX_RETRIES=60
RETRY_COUNT=0

while [ $RETRY_COUNT -lt $MAX_RETRIES ]; do
    log "Health check $((RETRY_COUNT + 1))/$MAX_RETRIES..."
    
    # Check if process is alive
    if ! ps -p $OLLAMA_PID > /dev/null; then
        log "❌ Process died! Last 50 log lines:"
        tail -n 50 /var/log/ollama.log
        exit 1
    fi
    
    # Check port binding
    if netstat -tlnp 2>/dev/null | grep -q "11434" || ss -tlnp 2>/dev/null | grep -q "11434"; then
        log "✅ Port 11434 is bound"
        
        # Try health check
        if curl -sf --max-time 2 http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then
            log "✅✅✅ Ollama is healthy and responding!"
            break
        else
            log "Port bound but not responding to HTTP yet..."
            log "Last 5 log lines:"
            tail -n 5 /var/log/ollama.log || true
        fi
    else
        log "Waiting for port 11434 to bind..."
    fi
    
    ((RETRY_COUNT++))
    sleep 2
done

if [ $RETRY_COUNT -eq $MAX_RETRIES ]; then
    log "❌ FATAL: Ollama failed to become healthy after $((MAX_RETRIES * 2)) seconds"
    log "Process status:"
    ps aux | grep ollama || true
    log "Port status:"
    netstat -tlnp 2>/dev/null || ss -tlnp || true
    log "Full Ollama log:"
    cat /var/log/ollama.log
    exit 1
fi

log "✅ Ollama engine is ready!"

# 5. Model provisioning
log "Step 5: Model provisioning"
MODEL_NAME="llama2-chat"
MODEL_FILE="/app/Modelfiles/Modelfile-all-cpu"

log "Listing available models..."
$OLLAMA_BIN list || log "No models yet"

if [ -f "$MODEL_FILE" ]; then
    log "📦 Found Modelfile at: $MODEL_FILE"
    log "Modelfile contents:"
    cat "$MODEL_FILE"
    log "Creating model: $MODEL_NAME"
    
    if $OLLAMA_BIN create "$MODEL_NAME" -f "$MODEL_FILE" 2>&1 | tee /tmp/model_create.log; then
        log "✅ Model created successfully"
    else
        log "⚠️ Model creation failed, trying fallback..."
        $OLLAMA_BIN pull llama3.2:3b || log "Fallback pull failed"
    fi
else
    log "⚠️ No Modelfile found at $MODEL_FILE"
    log "Directory contents:"
    ls -la /app/Modelfiles/ 2>/dev/null || log "Modelfiles directory doesn't exist"
    log "Pulling fallback model: llama3.2:3b..."
    $OLLAMA_BIN pull llama3.2:3b || log "Pull failed"
fi

log "Final model list:"
$OLLAMA_BIN list

# 6. Start FastAPI
log "Step 6: Starting FastAPI application"
cd /app
export PYTHONPATH=/app

log "Python version: $(python3 --version)"
log "Installed packages:"
pip3 list | grep -E "fastapi|uvicorn" || true

log "🤖 Starting uvicorn on port 8001..."

# Use exec to replace shell with uvicorn (proper PID 1 behavior)
exec uvicorn ai_pod.app.main:app \
    --host 0.0.0.0 \
    --port 8001 \
    --log-level debug