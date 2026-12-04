# Start the DeploySmart readiness engine (Windows PowerShell).
#   .\run_engine.ps1                      -> http://localhost:8090   (admin: /admin)
#   .\run_engine.ps1 -BindHost 0.0.0.0    to serve your LAN
param([string]$BindHost = "127.0.0.1", [int]$Port = 8090, [string]$Python = "py -3.12")
$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot
$venvPy = Join-Path $PSScriptRoot "engine\.venv\Scripts\python.exe"
if (-not (Test-Path $venvPy)) {
    Write-Host "Creating engine\.venv ..."
    Invoke-Expression "$Python -m venv engine\.venv"
    & $venvPy -m pip install -q --upgrade pip
    & $venvPy -m pip install -q -r engine\requirements.txt
    # private wheels: vendor\wheels (hash-checked) unless PRIVATE_WHEELS points elsewhere; always --no-deps
    $wheels = if ($env:PRIVATE_WHEELS) { $env:PRIVATE_WHEELS.Split(";") | Where-Object { $_ } } else {
        foreach ($line in Get-Content "vendor\wheels\SHA256SUMS.txt") {
            $hash, $name = $line -split "\s+", 2; $name = $name.TrimStart("*")
            $actual = (Get-FileHash -Algorithm SHA256 "vendor\wheels\$name").Hash.ToLower()
            if ($actual -ne $hash) { throw "checksum mismatch: $name" }
            "vendor\wheels\$name"
        }
    }
    foreach ($w in $wheels) { & $venvPy -m pip install -q --no-deps $w }
}
if (-not (Test-Path "engine\.env")) {
    Copy-Item "engine\.env.example" "engine\.env"
    Write-Host "Created engine\.env from the example - edit DS_LAN_BASE_URL and SMTP."
}
& $venvPy -c "import sprintcouncil, atlasforge, sf_smartgate, sf_smartroute, sf_smartllmcost, reportlab"
if ($LASTEXITCODE -ne 0) { Write-Host "Missing packages: install the private wheels via PRIVATE_WHEELS (see LAUNCH.md)."; exit 1 }
& $venvPy -m engine --host $BindHost --port $Port
