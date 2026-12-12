# Lint (ruff) and run the app's own tests (uses the project .venv).
# Usage: .\scripts\test-app.ps1 [extra pytest args]

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root ".venv\Scripts\python.exe"

Push-Location $root
try {
    & $python -m ruff check backend e2e
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & $python -m ruff format --check backend e2e
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & $python -m pytest backend\tests @args
    exit $LASTEXITCODE
}
finally {
    Pop-Location
}
