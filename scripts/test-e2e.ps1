# Run the Playwright suite (uses the project .venv). Runs from inside e2e\, so test paths are
# relative to e2e\ (e.g. tests/ui/test_login.py).
# The suite starts its own app server with a fresh database unless E2E_START_SERVER=false in .env.
#
# Run profiles (all optional, combine freely):
#   -Tag smoke|regression|api|viewer   only tests with that marker
#   -Browser chromium|firefox|webkit|all   default chromium; "all" = the three browsers
#   -Workers <n>|auto                  run in parallel with pytest-xdist (e.g. -Workers 4)
#   -Headed                            show the browser window
#   -Fast                              do not record trace/video/screenshot (about 30% faster)
#   -Trace                             keep the trace of EVERY test, not only failed ones
#   -Debug                             Playwright Inspector: step through the test (headed, 1 worker)
#   -DemoFailure                       also run the test that fails on purpose (shows artifacts)
#   -Report                            open e2e\reports\report.html when the run ends
# Anything else is passed to pytest unchanged.
#
# Examples:
#   .\scripts\test-e2e.ps1                                   # everything, headless Chromium
#   .\scripts\test-e2e.ps1 -Tag smoke                        # quick check (~10 s)
#   .\scripts\test-e2e.ps1 -Workers 4 -Report                # full suite in parallel, open report
#   .\scripts\test-e2e.ps1 -Browser all -Workers 4           # cross-browser
#   .\scripts\test-e2e.ps1 tests/ui/test_login.py -Headed --slowmo 500
#   .\scripts\test-e2e.ps1 -k terminate -Debug               # step through matching tests
#   .\scripts\test-e2e.ps1 -DemoFailure -k demo -Report      # see a failure with its artifacts
#
# Note: the switch names avoid the first letters of common pytest flags (-m -k -n -v -x -s -q)
# because PowerShell matches parameter-name prefixes: -m smoke still reaches pytest.

param(
    [ValidateSet("smoke", "regression", "api", "viewer")]
    [string]$Tag,
    [ValidateSet("chromium", "firefox", "webkit", "all")]
    [string]$Browser = "chromium",
    [string]$Workers,
    [switch]$Headed,
    [switch]$Fast,
    [switch]$Trace,
    [switch]$Debug,
    [switch]$DemoFailure,
    [switch]$Report
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root ".venv\Scripts\python.exe"

$pytestArgs = @()
if ($Tag) { $pytestArgs += @("-m", $Tag) }
$browsers = if ($Browser -eq "all") { @("chromium", "firefox", "webkit") } else { @($Browser) }
foreach ($b in $browsers) { $pytestArgs += @("--browser", $b) }
if ($Workers -and -not $Debug) { $pytestArgs += @("-n", $Workers) }
if ($Headed) { $pytestArgs += "--headed" }
if ($Fast) { $pytestArgs += @("--tracing=off", "--video=off", "--screenshot=off") }
if ($Trace) { $pytestArgs += "--tracing=on" }
if ($DemoFailure) { $pytestArgs += "--demo-failure" }
$pytestArgs += $args

Push-Location (Join-Path $root "e2e")
$oldPwDebug = $env:PWDEBUG
try {
    if ($Debug) { $env:PWDEBUG = "1" }   # opens the Playwright Inspector, pauses before each action
    Write-Host "pytest $($pytestArgs -join ' ')" -ForegroundColor DarkGray
    & $python -m pytest @pytestArgs
    $code = $LASTEXITCODE
    if ($Report) { Invoke-Item (Join-Path $root "e2e\reports\report.html") }
    exit $code
}
finally {
    $env:PWDEBUG = $oldPwDebug
    Pop-Location
}
