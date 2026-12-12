# LeaseFlow — Commands Log

> Every command that **changes state or runs something** (installs, venv, migrations, tests, servers,
> Docker, git, scaffolding) is appended here in order. Pure read-only inspection (`ls`, `cat`, `grep`)
> is not logged. Commands are written for **PowerShell** from the repo root `E:\playwright_poc`
> unless a different directory is given.
>
> Python commands always run inside the project venv (`.\.venv\Scripts\python ...` or after
> `.\.venv\Scripts\Activate.ps1`).

Entry format: `` `command` `` — purpose → result

---

## 2026-12-06 · Planning

Environment checks (read-only, recorded once for reference):

- `python --version` — check Python → 3.12.10
- `node --version` — check Node → v24.19.0
- `npm --version` — check npm → 11.17.0
- `git --version` — check git → 2.55.0.windows.5
- `docker --version` — check Docker → 29.8.0
- `psql --version` — check local PostgreSQL client → not installed (PostgreSQL will run in Docker)

No state-changing commands were run during planning.

## 2026-12-06 · Phase 0 (plan v1, then cut to v2)

- `git init` — create the repo → done (git defaulted to `master`)
- `git branch -M main` — rename the empty default branch to `main` → done
- `New-Item -ItemType Directory -Force backend\app\core, backend\app\modules, backend\app\api, backend\tests\api, backend\tests\unit, backend\seeds, docs\domain, e2e\tests, scripts` — v1 skeleton folders → done
- `py -3.12 -m venv .venv` — create the project venv → Python 3.12.10
- `.\.venv\Scripts\python -m pip install --upgrade pip -q` — upgrade pip → pip 26.3
- `.\.venv\Scripts\python -m pip install -e "backend[dev]" -r e2e\requirements.txt -q` — install v1 dependencies → **stopped by the user part-way** (partly installed: playwright 1.65.3, psycopg 3.3.9, pytest 9.2.0, SQLAlchemy 2.1.10, …)
- *Plan cut to v2 (minimal app, Playwright focus); `pyproject.toml` and `e2e\requirements.txt` rewritten.*
- `Remove-Item backend\app\core, backend\app\modules, backend\app\api, backend\seeds, docs\domain -Confirm:$false` — drop empty v1 folders → done
- `New-Item -ItemType Directory -Force backend\app\routers, backend\app\templates, backend\app\static, e2e\pages, e2e\api, e2e\data` — v2 folders → done

## 2026-12-06 · Phase 0 (plan v2 approved)

- `.\.venv\Scripts\python -m pip uninstall -y -q psycopg psycopg-binary leaseflow-backend` — remove leftover v1 packages → psycopg removed (leaseflow-backend was not installed)
- `Remove-Item -Recurse -Force backend\leaseflow_backend.egg-info -Confirm:$false` — remove stale v1 build metadata → done
- `.\.venv\Scripts\python -m pip install -q -e "backend[dev]" -r e2e\requirements.txt` — install v2 dependencies → fastapi 0.165.2, uvicorn 0.55.0, SQLAlchemy 2.1.10, Jinja2 3.1.6, pytest 9.2.0, playwright 1.65.3, pytest-playwright 0.10.0, pytest-html 4.2.0, pytest-xdist 3.8.0, Faker 40.69.0, ruff 0.17.6
- `Copy-Item .env.example .env` — create local env file → done
- `Remove-Item backend\tests\unit -Confirm:$false` — drop empty folder → done
- `.\.venv\Scripts\python -m pytest backend\tests -q` — first app test run → **failed**: "DLL load failed while importing _collections_cy: An Application Control policy has blocked this file" (SQLAlchemy compiled extension)
- `$env:DISABLE_SQLALCHEMY_CEXT='1'; .\.venv\Scripts\python -m pip install -q --force-reinstall --no-deps --no-binary sqlalchemy "sqlalchemy==2.1.10"` — reinstall SQLAlchemy as pure Python → 0 `.pyd` files left
- `.\.venv\Scripts\python -c "import sqlalchemy, pydantic_core, greenlet, httptools, watchfiles, websockets, yaml, playwright.sync_api; ..."` — check other compiled deps load under the policy → all OK
- `.\.venv\Scripts\python -m ruff format backend` / `ruff check backend` — format + lint → clean
- `.\.venv\Scripts\python -m pytest backend\tests -q` — app tests → 3 passed (httpx deprecation warning filtered in pyproject)
- `.\.venv\Scripts\python -m playwright install chromium` — download Playwright Chromium (headless shell 159.0.8154.6, ~124 MB) → installed to `%LOCALAPPDATA%\ms-playwright`
- `Copy-Item .env.example .env -Force` — refresh `.env` with E2E settings → done
- `.\.venv\Scripts\python -m pytest e2e -v` — Playwright smoke tests → 2 passed (32 s first run)
- `.\.venv\Scripts\python -m pytest e2e -q --durations=5` — timing check → 2 passed in 4.1 s
- `.\.venv\Scripts\python -m ruff format backend e2e` — format (after moving ruff config to root `ruff.toml`) → done
- `.\scripts\test-app.ps1 -q` — lint + app tests via script → clean, 3 passed
- `.\scripts\test-e2e.ps1 -q -m smoke` — smoke tests via script → 2 passed
- `.\.venv\Scripts\python -m uvicorn app.main:app --app-dir backend --port 8000` — manual check (background) → `/api/health` = `{"status":"ok","database":"ok"}`; `/health` page checked in the browser
- `Stop-Process -Id <pid of port 8000> -Confirm:$false` — stop the manual-check server → stopped

## 2026-12-06 · Phase 1

- `.\.venv\Scripts\python -m pytest backend\tests\unit -q` — calculation unit tests → 18 passed
- `Remove-Item backend\app\templates\home.html -Confirm:$false` — old Phase 0 home page replaced by the dashboard → done
- `.\.venv\Scripts\python -m ruff check backend --fix` / `ruff format backend` — lint + format → fixed long lines; `N818` ignored in `ruff.toml`
- `.\.venv\Scripts\python -c "...create_app(Settings(database_url='sqlite://', enable_test_api=True))..."` — import check of the app → OK
- `.\.venv\Scripts\python -m pytest backend\tests -q` — all app tests → first run 4 failed / 80 passed (old home test, `.env` enabling test API, Starlette `UploadFile` check); fixed → **84 passed** (~20 s)
- `.\.venv\Scripts\python -m uvicorn app.main:app --app-dir backend --port 8000` — manual check in the browser (background): login, dashboard, quote preview €559.17, Q-00001 → C-00001, terminate dialog validation, customers list → all OK
- `Stop-Process -Id <pid of port 8000> -Confirm:$false` — stop the manual-check server → stopped
- `Remove-Item leaseflow.db -Confirm:$false` — remove dev DB with manual-test data (recreated and re-seeded on next start) → done
- `.\scripts\test-app.ps1 -q` — lint + app tests → clean, 84 passed
- `.\scripts\test-e2e.ps1 -q` — Playwright smoke tests (updated for login redirect) → 2 passed

## 2026-12-06 · Phase 2

- `.\.venv\Scripts\python -m ruff format e2e` / `ruff check e2e --fix` — format + lint the framework → one long line fixed, then clean
- `.\scripts\test-e2e.ps1 -q` — first full run → 4 failed / 21 passed (flash locator included the × close button)
- `.\scripts\test-e2e.ps1 -q tests/ui/test_customers_crud.py -k ...` — failed: script still prefixed `e2e` (path not found) → script changed to run from `e2e\`
- `.\.venv\Scripts\python -m pytest e2e/tests/ui/test_customers_crud.py -q -k "..."` — failure details → same flash cause
- `.\scripts\test-e2e.ps1 -q` — after fix → 25 passed (16 s)
- `.\scripts\test-e2e.ps1 -q -p no:randomly` (×2) — repeat runs for flakiness → 25 passed both times
- `.\scripts\test-e2e.ps1 -q -n 2` — parallel run, each worker its own server → 25 passed (18 s)
- `.\scripts\test-app.ps1 -q` — ruff (backend + e2e) + app tests → clean, 84 passed

## 2026-12-06 · Phase 3

- `.\.venv\Scripts\python -c "... calculate(...) for c in LEASE_CASES ..."` — cross-check hand-calculated lease cases against the app → 5/5 match
- `printf ... > e2e\data\csv\*.csv` (Git Bash) — create sample upload files (valid, mixed, bad header, header only) → done
- `.\.venv\Scripts\python -m ruff format e2e` / `ruff check e2e --fix` — after each new test file → clean
- `.\scripts\test-e2e.ps1 -q tests/ui/test_customers_list.py` → 1 failed (my expected search list missed "Iris Software"), fixed → pass
- `.\scripts\test-e2e.ps1 -q tests/ui/test_vehicles.py tests/ui/test_customers_list.py` → 46 passed
- `.\scripts\test-e2e.ps1 -q tests/ui/test_quotes.py tests/ui/test_contracts.py tests/ui/test_network.py` → failures: preview panel visible despite `hidden` (**app bug**, fixed in `app.css`) → 28 passed
- `.\scripts\test-e2e.ps1 -q tests/ui/test_business_flow.py tests/ui/test_quotes.py` → 1 failed (my hand calculation 713.33 wrong, correct 711.67), fixed
- `.\scripts\test-e2e.ps1 -q tests/api tests/ui/test_viewer.py tests/ui/test_business_flow.py` → 71 passed (lifecycle expectation corrected to 546.25 before the run)
- `.\scripts\test-e2e.ps1 -q` (×2) — full suite → 170 passed (69 s, 67 s)
- `.\scripts\test-e2e.ps1 -q -n 4` — full suite, 4 workers → 170 passed (44 s)
- `.\scripts\test-e2e.ps1 -q -m smoke` → 10 passed · `-m api` → 62 passed
- `.\scripts\test-app.ps1 -q` — lint + app tests → clean, 84 passed
- `..\.venv\Scripts\python -m pytest --collect-only -q` (in `e2e\`) — test count per file → 170

## 2026-12-06 · Phase 4

- `..\.venv\Scripts\python -m pytest -q -m smoke` (in `e2e\`) — first run with `--html`/`--junitxml`/artifact options in `pytest.ini` → 10 passed, `reports/report.html` + `junit.xml` written
- `..\.venv\Scripts\python -m pytest -q --demo-failure tests/ui/test_report_demo.py tests/ui/test_smoke.py` — deliberate failure → 1 failed (expected), 2 passed; `reports/test-results/<test>/` holds screenshot, video, `trace-1.zip` (browser) and `trace-2.zip` (API calls); all attached to the HTML report
- `..\.venv\Scripts\playwright.exe show-trace --help` — check the trace viewer command → available
- `time pytest -q` (in `e2e\`) — full suite with tracing + video + screenshot recording → 170 passed, 99.6 s (Phase 3 without recording: 67 s)
- `pytest -q --video=off` → 170 passed, 93.7 s · `--video=off --tracing=off` → 170 passed, 77.6 s (tracing costs ~16 s, video ~6 s)
- `pytest -q -n 4` → 170 passed, 71.1 s · `-n auto` (8 workers) → 170 passed, 78.3 s · `-n 2` → 170 passed, 72.1 s
- `pytest -q -n 4 --video=off` → 170 passed, 60.1 s · `-n 4 --video=off --tracing=off` → 170 passed, 47.4 s
- `.\.venv\Scripts\python -m playwright install firefox webkit` — browsers for cross-browser runs → Firefox 1572, WebKit 2388 installed (not blocked by Application Control)
- `pytest -q -m smoke --browser firefox --browser webkit` → 20 passed (40 s)
- `pytest -q -n 4 --browser firefox --browser webkit` → 283 passed, **1 error** (`read ECONNRESET` on `/api/test/seed`: uvicorn closed an idle keep-alive connection after 5 s) → e2e server now runs with `--timeout-keep-alive 300`
- `pytest -q -n 4 --browser firefox --browser webkit` (rerun after fix) → 284 passed (226 s)
- `.\scripts\test-e2e.ps1 -m smoke -k login -q --collect-only` / `-Tag api -Browser all -Workers 2 -Fast -q --collect-only` — check script switches and pytest pass-through → correct pytest command lines
- `.\scripts\test-e2e.ps1 -Tag smoke -Workers 2 -q` → 10 passed · `-DemoFailure -k demo -q` → 1 failed (expected), artifacts + report extras present
- `.\.venv\Scripts\python -m ruff check e2e backend` / `ruff format --check e2e backend` → clean
- `.\scripts\test-e2e.ps1 -Browser all -Workers 4 -q` — final check, all three browsers → **398 passed** (282 s)
- `.\scripts\test-app.ps1 -q` — lint + app tests → clean, 84 passed

## 2026-12-12 — GitHub push
- `git add -A` + `git commit -m "Initial commit: LeaseFlow Lite app and Playwright framework"` — first commit (user said "start") → done
- `gh repo create playwright_poc --private --source . --remote origin --push` — create private repo and push `main` → see result in TRACKER
