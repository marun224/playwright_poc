# Start LeaseFlow Lite on http://localhost:8000 with auto-reload (uses the project .venv).
# Usage: .\scripts\run-app.ps1 [-Port 8000]
param([int]$Port = 8000)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root ".venv\Scripts\python.exe"

Push-Location $root
try {
    & $python -m uvicorn app.main:app --reload --app-dir backend --port $Port
}
finally {
    Pop-Location
}
