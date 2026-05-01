#!/bin/bash
# run.sh: Script to launch the entire SmartTasks development system (Frontend + SonarQube)

echo "--- Launching SmartTasks Development System ---"

# --- Log file setup ---
LOG_DIR="./logs"
mkdir -p "$LOG_DIR" # Create the logs directory if it doesn't exist
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
LOG_FILE="$LOG_DIR/docker_compose_launch_$TIMESTAMP.txt"

function timestamp_tee() {
    while IFS= read -r line; do
        echo "$(date +'%Y-%m-%d %H:%M:%S') | $line"
    done | tee -a "$LOG_FILE"
}

# Function to ask a yes/no question
ask_yes_no() {
    while true; do
        read -p "$1 (y/n): " yn
        case $yn in
            [Yy]* ) return 0;;
            [Nn]* ) return 1;;
            * ) echo "Please answer yes or no.";;
        esac
    done
}


echo "All build and launch logs will be saved to: $LOG_FILE"
echo "--- Docker Compose Log Start: $(date) ---" | timestamp_tee

# --- Prerequisite File & Configuration Checks (SonarQube parts removed for brevity, assuming ENV/properties are handled) ---
echo "" | timestamp_tee
echo "--- Verifying Prerequisites & System Configuration ---" | timestamp_tee

# Check for .env.local and create if it doesn't exist
ENV_LOCAL_FILE="frontend/.env.local"
if [ ! -f "$ENV_LOCAL_FILE" ]; then
    echo "Creating empty .env.local file at $ENV_LOCAL_FILE..." | timestamp_tee
    touch "$ENV_LOCAL_FILE"
fi

# NOTE: SonarQube checks and password handling have been omitted here.
# Assuming the necessary environment variables (like SONAR_ADMIN_PASSWORD_SECRET) 
# are being handled by your preceding script logic or external shell.

# --- Docker Compose Execution ---
echo "" | timestamp_tee
echo "--- Starting Docker Containers ---" | timestamp_tee

# Optional: Clean up previous Docker resources before starting
echo "Attempting to clean up previous Docker resources..." | timestamp_tee
docker compose -f docker-compose.yml -f docker-compose.dev.yml down -v --remove-orphans 2>&1 | timestamp_tee
DOCKER_COMPOSE_DOWN_EXIT_CODE=${PIPESTATUS[0]}
if [ $DOCKER_COMPOSE_DOWN_EXIT_CODE -ne 0 ]; then
    echo "Warning: docker compose down failed. Attempting to proceed, but check logs." | timestamp_tee
fi

# FIX: Launch ONLY the defined, core services (frontend, backend, redis).
echo "Building and launching core Docker containers (frontend, backend, redis)..." | timestamp_tee
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d --build frontend backend redis 2>&1 | timestamp_tee
DOCKER_COMPOSE_UP_EXIT_CODE=${PIPESTATUS[0]}

if [ $DOCKER_COMPOSE_UP_EXIT_CODE -ne 0 ]; then
    echo "!!! Error: Failed to launch core Docker services. Check the log file for details: $LOG_FILE !!!" | timestamp_tee
    echo "--- Docker Compose Log End: $(date) ---" | timestamp_tee
    exit 1
fi

# NOTE: The SonarQube initializer step (sonarqube_init) is removed entirely from this version
# because the core sonarqube service is undefined.

echo "--- SmartTasks Development System Launched Successfully ---" | timestamp_tee
echo "Frontend available at:        http://localhost:3045" | timestamp_tee
echo "Backend API port:             http://localhost:8050" | timestamp_tee
echo "Ollama Debug port:            http://localhost:11434" | timestamp_tee
echo " " | timestamp_tee
echo "Full logs can be found in: $LOG_FILE" | timestamp_tee