# PowerShell script to create a virtual environment and run apply_patches.py

# ------------------------------
# ✅ Resolved: Python executable discovery
# ------------------------------
$python = Get-Command python | Select-Object -ExpandProperty Source

# ------------------------------
# 📁 Define paths
# ------------------------------
$venvPath = "patches-venv"
$requirementsPath = "requirements-patches.txt"

# ------------------------------
# 🔍 Check for broken venv and reset if needed
# ------------------------------
$brokenActivate = Join-Path $venvPath "Scripts\Activate.ps1"
if ((Test-Path $brokenActivate) -and (Get-Content $brokenActivate | Select-String "/Library/Developer/CommandLineTools")) {
    Write-Host "⚠️ Detected broken venv from incorrect Python path. Deleting and recreating..."
    Remove-Item -Recurse -Force $venvPath
}

# ------------------------------
# 🚀 Create virtual environment if it doesn't exist
# ------------------------------
if (!(Test-Path $venvPath)) {
    Write-Host "🚀 Creating virtual environment: $venvPath..."
    & $python -m venv $venvPath
}

# ------------------------------
# 🔄 Activate virtual environment
# ------------------------------
Write-Host "🔄 Activating virtual environment..."
$venvActivate = ".\$venvPath\Scripts\Activate.ps1"
if (Test-Path $venvActivate) {
    & $venvActivate
} else {
    Write-Host "❌ ERROR: Virtual environment activation script not found!"
    exit 1
}

# ------------------------------
# ⚙️ Set encoding for PowerShell + Python
# ------------------------------
Write-Host "⚙️ Setting console and Python encoding to UTF-8..."
$OutputEncoding = [System.Text.Encoding]::UTF8
$env:PYTHONIOENCODING = "utf-8"

# ------------------------------
# 📦 Upgrade pip and setuptools
# ------------------------------
Write-Host "📦 Upgrading pip and setuptools..."
& $python -m pip install --upgrade pip setuptools

# ------------------------------
# 📦 Install dependencies
# ------------------------------
if (Test-Path $requirementsPath) {
    Write-Host "📦 Installing dependencies from requirements.txt..."
    & $python -m pip install -r $requirementsPath
} else {
    Write-Host "❌ ERROR: requirements.txt file not found!"
    exit 1
}

# ------------------------------
# 🔁 Reinstall key patch system dependencies
# ------------------------------
Write-Host "🔁 Reinstalling/upgrading core dependencies (jsonschema, unidiff, etc.)..."
& $python -m pip install --upgrade --force-reinstall `
    jsonschema `
    unidiff==0.7.5 `
    watchdog `
    python-dotenv==1.0.0 `
    requests `
    pyyaml `
    fast_diff_match_patch `
    fuzzywuzzy `
    zaproxy `
    pandas `
    setuptools

# ------------------------------
# 🚀 Run the patch management system
# ------------------------------
Write-Host "🚀 Running apply_patches.py..."
& $python apply_patches.py --watch
