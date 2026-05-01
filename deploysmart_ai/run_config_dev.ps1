<#
.SYNOPSIS
Launches the SmartTasks AI system (Gateway, AI-Pod, Redis).
Performs a mandatory check for critical configuration variables (secrets, email, CRM).
#>
#Requires -RunAsAdministrator

function Get-MandatoryValue {
    param(
        [Parameter(Mandatory=$true)]
        [string]$EnvVarName,
        [string]$PromptText,
        [string]$DefaultValue = ""
    )
    
    $value = $env:$EnvVarName
    if ([string]::IsNullOrEmpty($value)) {
        Write-Host "--- Configuration Required ---" -ForegroundColor Yellow
        $inputPrompt = "$PromptText (`$Env:$EnvVarName) - Current: '$DefaultValue' (ENTER to accept): "
        
        # Read user input
        $newValue = Read-Host $inputPrompt
        
        if ([string]::IsNullOrEmpty($newValue) -and [string]::IsNullOrEmpty($DefaultValue)) {
            Write-Host "ERROR: $EnvVarName is mandatory and cannot be empty." -ForegroundColor Red
            exit 1
        } elseif ([string]::IsNullOrEmpty($newValue)) {
            $value = $DefaultValue
        } else {
            $value = $newValue
        }

        # Set variable for the current session
        $env:$EnvVarName = $value
        
        # Write to .env.local (This assumes Docker Compose reads a sourced .env file or gets env vars passed)
        # Note: Writing to .env.local directly is a common dev practice but not for secrets in prod.
        Add-Content -Path ".env.local" -Value "$EnvVarName=$value" -Force
        Write-Host "Set $EnvVarName to '$value'" -ForegroundColor Cyan
    } else {
        Write-Host "Config $EnvVarName found." -ForegroundColor DarkGreen
    }
    return $value
}

# --- 1. Load Existing .env.local ---
if (Test-Path ".env.local") {
    Write-Host "Loading existing .env.local file..." -ForegroundColor Green
    Get-Content ".env.local" | ForEach-Object {
        if ($_ -match "^([A-Z_]+)=(.*)$") {
            $Env:$(($Matches[1]).Trim()) = $($Matches[2]).Trim()
        }
    }
}

# --- 2. Mandatory Configuration Checks ---
Write-Host "`n--- Checking Critical System Configurations ---" -ForegroundColor Yellow

# A. CORE SECRETS
Get-MandatoryValue -EnvVarName "JWT_SECRET" -PromptText "Enter JWT 256-bit Secret Key" -DefaultValue "a-secure-jwt-secret-1234567890abcdefghijklmnopqrstuvwxyz"
Get-MandatoryValue -EnvVarName "ADMIN_SESSION_SECRET" -PromptText "Enter Admin Dashboard Session Key" -DefaultValue "admin-session-key-for-dashboard-control"

# B. EMAIL (AWS SES/RESEND SMTP)
Write-Host "`n-- AWS SES / Resend Configuration --" -ForegroundColor Green
Get-MandatoryValue -EnvVarName "RESEND_API_KEY" -PromptText "Enter Resend/SES API Key (or SMTP Password for SES)" -DefaultValue "re_your_resend_api_key"
Get-MandatoryValue -EnvVarName "FROM_EMAIL" -PromptText "Enter Verified Sender Email Address (e.g., no-reply@yourdomain.com)" -DefaultValue "no-reply@yourdomain.com"
# Optional: SMTP Host/Port if using direct SMTP
# Get-MandatoryValue -EnvVarName "SMTP_HOST" -PromptText "Enter SMTP Host (e.g., email-smtp.us-east-1.amazonaws.com)" -DefaultValue "email-smtp.us-east-1.amazonaws.com"

# C. DATA FABRIC / CRM INTEGRATION
Write-Host "`n-- CRM Integration / Data Fabric --" -ForegroundColor Green
Get-MandatoryValue -EnvVarName "SUITECRM_API_URL" -PromptText "Enter SuiteCRM API Base URL" -DefaultValue "https://crm.smarttasks.cloud/api/v8"
Get-MandatoryValue -EnvVarName "SUITECRM_USERNAME" -PromptText "Enter SuiteCRM Username (for API access)" -DefaultValue "api_user"
Get-MandatoryValue -EnvVarName "SUITECRM_PASSWORD" -PromptText "Enter SuiteCRM Password (for API access)" -DefaultValue "very_secure_crm_pass"
Get-MandatoryValue -EnvVarName "DATA_FABRIC_TOKEN" -PromptText "Enter Data Fabric Access Token (for internal pipelines)" -DefaultValue "data-fabric-internal-token-prod-only"

# D. PUBLIC DOMAIN / SSL CONFIG
Write-Host "`n-- Public Domain / Caddy SSL Config --" -ForegroundColor Green
Get-MandatoryValue -EnvVarName "CLOUDFLARE_API_TOKEN" -PromptText "Enter Cloudflare API Token (for Caddy Wildcard SSL, required for prod)" -DefaultValue "none"
Get-MandatoryValue -EnvVarName "PUBLIC_APP_DOMAIN" -PromptText "Enter Public App Domain (e.g., app.yourdomain.com)" -DefaultValue "app.yourdomain.com"


# --- 3. Run System ---
Write-Host "`n--- Launching Docker Compose System ---" -ForegroundColor Green
Write-Host "Building and launching containers (Gateway, AI-Pod, Redis, Caddy)..."

# Ensure Caddyfile is present before launch (assuming it's already there from previous steps)
if (-not (Test-Path "Caddyfile")) {
    Write-Host "CRITICAL ERROR: Caddyfile is missing. Please create it first." -ForegroundColor Red
    exit 1
}

# Run Docker Compose
docker compose up -d --build 
if ($LASTEXITCODE -ne 0) {
    Write-Host "!!! FATAL ERROR: Docker Compose launch failed. Check container logs. !!!" -ForegroundColor Red
    exit 1
}

Write-Host "`n--- Deployment Successful ---" -ForegroundColor Green
Write-Host "Frontend Access:   http://localhost:3045 (via direct frontend service)" -ForegroundColor Cyan
Write-Host "Gateway/Caddy:     https://app.yourdomain.com (Requires DNS mapping in Prod)" -ForegroundColor Cyan
Write-Host "Admin Panel:       http://localhost:8001/admin" -ForegroundColor Cyan