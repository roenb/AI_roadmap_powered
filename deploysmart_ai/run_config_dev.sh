#!/bin/bash
# run_config_dev.sh: Interactive system control script (Launch, Config, Reset).
# Designed for local macOS/Linux testing using Docker Compose.
# Features: Fail-to-Production logic with development overrides.

# Exit immediately if a command exits with a non-zero status
set -e

# --- Environment Variable Logic ---
# Default to "production" if no argument is passed 
TARGET_ENV=${1:-production}
# Standardize "dev" to "development" for consistency with internal logic
if [ "$TARGET_ENV" = "dev" ]; then
    TARGET_ENV="development"
fi

# --- Configuration File Path ---
ENV_FILE=".env.local"

# --- Helper Function to Prompt for and Persist Mandatory Variables ---
get_mandatory_value() {
    local var_name=$1
    local prompt_text=$2
    local default_value=$3
    # Use eval to get current value robustly
    local current_value=$(eval echo "\$$var_name")

    if [ -z "$current_value" ]; then
        echo -e "\n--- Configuration Required ---"
        echo -e "$prompt_text (\$$var_name) - Current: '$default_value' (Enter to accept): "
        
        read -r new_value

        if [ -z "$new_value" ] && [ -z "$default_value" ]; then
            echo "ERROR: $var_name is mandatory and cannot be empty." >&2
            exit 1
        elif [ -z "$new_value" ]; then
            export "$var_name"="$default_value"
        else
            export "$var_name"="$new_value"
        fi

        # Write/Update the .env.local file
        update_env_file "$var_name" "${!var_name}"
    else
        echo "Config $var_name found."
    fi
}

# --- Helper Function to Update the .env.local File ---
update_env_file() {
    local var_name=$1
    local value=$2
    if ! grep -q "^$var_name=" "$ENV_FILE" 2>/dev/null; then
        echo "$var_name=\"$value\"" >> "$ENV_FILE"
    else
        # Use sed to update the line safely (compatible with macOS/GNU sed) [cite: 5]
        sed -i.bak "s|^$var_name=.*|$var_name=\"$value\"|" "$ENV_FILE" && rm "${ENV_FILE}.bak"
    fi
}

# --- Function to Run Configuration Prompts ---
run_config_prompts() {
    echo -e "\n======================================================="
    echo "       STARTING SYSTEM CONFIGURATION ($TARGET_ENV)"
    echo "======================================================="
    
    # 1. Load Existing .env.local
    if [ -f "$ENV_FILE" ]; then
        echo "Loading existing $ENV_FILE file..."
        source "$ENV_FILE"
    else
        echo "Creating new $ENV_FILE..."
        touch "$ENV_FILE"
    fi

    # Integrated: Persist the target environment to the env file
    update_env_file "APP_ENV" "$TARGET_ENV"

    # A. CORE SECRETS
    get_mandatory_value "JWT_SECRET" "Enter JWT 256-bit Secret Key" "a-secure-jwt-secret-1234567890abcdefghijklmnopqrstuvwxyz"
    get_mandatory_value "ADMIN_SESSION_SECRET" "Enter Admin Dashboard Session Key" "admin-session-key-for-dashboard-control"

    # B. AWS SES / SMTP EMAIL SYSTEM (MOCK/DEV)
    echo -e "\n-- Email Service Configuration --"
    get_mandatory_value "RESEND_API_KEY" "Enter Resend API Key" "re_mock_resend_key_local_dev"
    get_mandatory_value "FROM_EMAIL" "Enter Verified Sender Email Address" "services@smarttasks.cloud"
    get_mandatory_value "DEV_EMAIL_BYPASS" "Enable email bypass (logs code to console)?" "true"
    get_mandatory_value "DEV_MAGIC_CODE" "Enter Magic bypass code" "123456"

    # C. SUITECRM OAUTH2 CLIENT AND CREDENTIALS
    echo -e "\n-- SuiteCRM API Integration --"
    get_mandatory_value "SUITECRM_API_URL" "Enter SuiteCRM BASE URL" "https://crm.smarttasks.cloud"
    get_mandatory_value "SUITECRM_USERNAME" "Enter SuiteCRM Username" "api_user"
    get_mandatory_value "SUITECRM_PASSWORD" "Enter SuiteCRM Password" "very_secure_crm_pass"
    get_mandatory_value "SUITECRM_CLIENT_ID" "Enter SuiteCRM OAuth Client ID" "e3cbd11e-f81c-47f8-49d8-69301ca7b227"
    get_mandatory_value "SUITECRM_CLIENT_SECRET" "Enter SuiteCRM OAuth Client Secret" "Your_OAuth_Client_Secret_Hash"

    # D. STRIPE BILLING INTEGRATION
    echo -e "\n-- Stripe Billing (Test Keys) --"
    get_mandatory_value "STRIPE_SECRET_KEY" "Enter Stripe Secret Key" "sk_test_mock_secret_local"
    get_mandatory_value "STRIPE_WEBHOOK_SECRET" "Enter Stripe Webhook Secret" "whsec_mock_webhook_local"

    # E. PUBLIC DOMAIN / LLM ROUTING
    echo -e "\n-- Public Domain / LLM Config --"
    get_mandatory_value "CLOUDFLARE_API_TOKEN" "Enter Cloudflare API Token" "none"
    get_mandatory_value "PUBLIC_APP_DOMAIN" "Enter Public App Domain" "app.localdomain.com"
    get_mandatory_value "LLM_ROUTE_URL" "LLM Router Endpoint" "http://llm-router:8008/llm/generate"
    get_mandatory_value "S3_DATA_VAULT_BUCKET" "S3 Mock Bucket Name" "smarttasks-local-data-vault"
    
    # F. LINKEDIN OAUTH (Integrated for EntryLightbox Sync)
    echo -e "\n-- LinkedIn OAuth Configuration --"
    get_mandatory_value "LINKEDIN_CLIENT_ID" "Enter LinkedIn Client ID" "86abc123def456"
    get_mandatory_value "LINKEDIN_CLIENT_SECRET" "Enter LinkedIn Client Secret" "Your_LinkedIn_Secret_Hash"
    get_mandatory_value "LINKEDIN_REDIRECT_URI" "LinkedIn Redirect URI" "http://localhost:3043/api/v1/auth/callback"

    # G. HOT RELOAD CONTROLS
    get_mandatory_value "CHOKIDAR_USEPOLLING" "Enable File Polling for Hot Reload?" "true"
}

# --- Function to Launch System ---
launch_system() {
    # 1. Run configuration checks and load environment
    run_config_prompts

    echo -e "\n---\n--- Build Option ---"
    echo "Choose build option (Enter 1 or 2):"
    echo "1) Build using cache (Faster)"
    echo "2) Full rebuild without cache (--no-cache)"
    read -r build_option

    BUILD_FLAG=""
    if [ "$build_option" = "2" ]; then
        BUILD_FLAG="--no-cache"
    fi

    echo "Building and launching containers in $TARGET_ENV mode..."
    
    # Pass the APP_ENV directly to Docker Compose 
    APP_ENV=$TARGET_ENV docker compose build $BUILD_FLAG
    APP_ENV=$TARGET_ENV docker compose up -d

    echo -e "\n======================================================="
    echo "--- Deployment Successful: AI Reality Engine Online ---"
    echo "======================================================="
    echo "ENVIRONMENT:         $TARGET_ENV"
    echo "FRONTEND ACCESS:     http://localhost:3045"
    echo "GATEWAY API (Stats): http://localhost:3043/api/v1/public/stats"
    echo "CADDY SSL PROXY:     https://${PUBLIC_APP_DOMAIN}"
    
    if [ "$TARGET_ENV" = "development" ]; then
        echo -e "\nHOT RELOAD ACTIVE: Edit files in /frontend or /gateway to see live changes."
    else
        echo -e "\nPRODUCTION MODE: Optimization active. Hot reload disabled."
    fi
    
    echo "======================================================="
}

# --- Function to Reset System ---
reset_system() {
    echo -e "\n======================================================="
    echo "         ⚠️ WARNING: FULL SYSTEM RESET INITIATED ⚠️"
    echo "======================================================="
    read -r -p "Delete all persistent data and config? (yes/NO): " confirm_reset
    if [[ ! "$confirm_reset" =~ ^[yY][eE][sS]$ ]]; then
        echo "Reset cancelled."
        exit 0
    fi

    docker compose down -v --remove-orphans
    rm -f "$ENV_FILE" "$ENV_FILE.bak"
    docker volume ls -q -f name=ollama_ | xargs docker volume rm 2>/dev/null || true
    docker volume ls -q -f name=redis_ | xargs docker volume rm 2>/dev/null || true
    docker volume ls -q -f name=caddy_ | xargs docker volume rm 2>/dev/null || true
    echo -e "\n✅ System fully reset."
}

# --- Main Execution ---
case "$TARGET_ENV" in
    development|production)
        launch_system
        ;;
    reset)
        reset_system
        ;;
    config)
        run_config_prompts
        echo -e "\nConfiguration complete."
        ;;
    *) 
        # If the target env wasn't recognized as a primary command, treat it as TARGET_ENV
        launch_system
        ;;
esac