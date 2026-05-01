# run.ps1: Script to launch the entire SmartTasks development system (Frontend + Backend)

Write-Host "--- Launching SmartTasks Development System ---" -ForegroundColor Green

# --- Helper Functions ---
# Function to ask a yes/no question
function Ask-YesNo {
    param (
        [string]$Question
    )
    while ($true) {
        $response = Read-Host -Prompt "$Question (y/n)"
        if ($response -eq 'y' -or $response -eq 'Y') { return $true }
        if ($response -eq 'n' -or $response -eq 'N') { return $false }
        Write-Host "Please answer yes or no."
    }
}

# --- Prerequisite File & Configuration Checks ---
Write-Host ""
Write-Host "--- Verifying Prerequisites & System Configuration ---" -ForegroundColor Yellow

# Check for frontend/.env.local and create if it doesn't exist
$envFile = "frontend\.env.local"
if (-not (Test-Path $envFile)) {
    Write-Host "Creating empty .env.local file at $envFile..."
    New-Item -Path $envFile -ItemType File -Force | Out-Null
}

# Check for frontend/sonar-project.properties and create if it doesn't exist
$sonarPropsFile = "frontend\sonar-project.properties"
if (-not (Test-Path $sonarPropsFile)) {
    Write-Host "Creating default sonar-project.properties file at $sonarPropsFile..."
    $defaultSonarProps = @"
# Project Identification
sonar.projectKey=smarttasks-frontend
sonar.projectName=SmartTasks Frontend
sonar.projectVersion=1.0

# Path Configuration
sonar.sources=src
sonar.inclusions=src/**/*.js,src/**/*.jsx,src/**/*.ts,src/**/*.tsx
sonar.exclusions=**/node_modules/**,**/*.test.*,**/__tests__/**,**/public/**,**/*.stories.*,**/*.config.*,**/*.spec.*

# Encoding and TypeScript support
sonar.sourceEncoding=UTF-8
sonar.typescript.tsconfigPath=tsconfig.json

# SonarQube Server - IMPORTANT: This should be reachable from the scanner's perspective
# The init script will update sonar.login
sonar.host.url=http://sonarqube:9010
"@
    Set-Content -Path $sonarPropsFile -Value $defaultSonarProps
}


# Check for NEXT_PUBLIC_TOOL_AUTOMATION_ENABLED
$automationEnabledLine = Get-Content $envFile | Select-String "NEXT_PUBLIC_TOOL_AUTOMATION_ENABLED" -ErrorAction SilentlyContinue
if ([string]::IsNullOrEmpty($automationEnabledLine)) {
    Write-Host ""
    Write-Host "Configuration needed for Project Control:" -ForegroundColor Cyan
    Write-Host " - Global Control (true): For dedicated tools with a predefined set of pipelines. Automates setup on launch."
    Write-Host " - Local Control (false): For general-purpose use. Enables UI pages to manually create projects and pipelines."
    if (Ask-YesNo "Do you want to enable Global Project Control (automated setup)?") {
        Write-Host "Enabling Global Project Control."
        Add-Content -Path $envFile -Value "NEXT_PUBLIC_TOOL_AUTOMATION_ENABLED=true"
    } else {
        Write-Host "Enabling Local Project Control (manual setup via UI)."
        Add-Content -Path $envFile -Value "NEXT_PUBLIC_TOOL_AUTOMATION_ENABLED=false"
    }
} else {
    $automationEnabledValue = ($automationEnabledLine -split '=')[1]
    Write-Host "Project Automation is currently set to: $automationEnabledValue"
}


# --- Smart SonarQube Password Handling (Retained but optional if you delete the files) ---
$passwordFile = ".\sonarqube_admin_password.txt"
if (Test-Path $passwordFile) {
    Write-Host ""
    Write-Host "Found an existing SonarQube password file ('$passwordFile')." -ForegroundColor Cyan
    if (Ask-YesNo "Do you want to reuse the existing password?") {
        Write-Host "Reusing existing SonarQube password."
        $env:SONAR_ADMIN_PASSWORD_SECRET = Get-Content $passwordFile
    } else {
        Write-Host "Generating a new SonarQube admin password..."
        $generatedAdminPassword = -join ((48..57) + (65..90) + (97..122) | Get-Random -Count 20 | ForEach-Object {[char]$_})
        $env:SONAR_ADMIN_PASSWORD_SECRET = $generatedAdminPassword
        Set-Content -Path $passwordFile -Value $generatedAdminPassword
        Write-Host "Generated new SonarQube admin password and saved it to: $passwordFile"
    }
} else {
    Write-Host ""
    Write-Host "SonarQube password file not found. Generating a new one..." -ForegroundColor Cyan
    $generatedAdminPassword = -join ((48..57) + (65..90) + (97..122) | Get-Random -Count 20 | ForEach-Object {[char]$_})
    $env:SONAR_ADMIN_PASSWORD_SECRET = $generatedAdminPassword
    Set-Content -Path $passwordFile -Value $generatedAdminPassword
    Write-Host "Generated SonarQube admin password and saved it to: $passwordFile"
    Write-Host "IMPORTANT: Remember to add this file to your .gitignore!" -ForegroundColor Magenta
}

Write-Host ""
Write-Host "NOTE: SonarQube services are skipped. Final environment variables are visible in container logs."


# --- Docker Compose Execution ---
Write-Host ""
Write-Host "--- Starting Docker Containers ---" -ForegroundColor Yellow

# Optional: Clean up previous Docker resources before starting
Write-Host "Attempting to clean up previous Docker resources..."
docker compose -f docker-compose.yml -f docker-compose.dev.yml down -v --remove-orphans
if ($LASTEXITCODE -ne 0) {
    Write-Host "Warning: docker compose down failed. Attempting to proceed." -ForegroundColor Yellow
}

# FIX: Launch ONLY the defined core services: frontend, backend, redis
Write-Host "Building and launching core Docker containers (frontend, backend, redis)..."
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d --build frontend backend redis
if ($LASTEXITCODE -ne 0) {
    Write-Host "!!! Error: Failed to launch core Docker services. Check Docker logs for details. !!!" -ForegroundColor Red
    exit 1
}

# SonarQube initialization step REMOVED (Lines 125-128 in the original script)

Write-Host ""
Write-Host "--- SmartTasks Development System Launched Successfully ---" -ForegroundColor Green
Write-Host "Frontend available at:        http://localhost:3045"
Write-Host "Backend API port:             http://localhost:8050"
Write-Host "Ollama Debug port:            http://localhost:11434"
Write-Host ""
Write-Host "You can now test your WebSocket connection on the frontend."