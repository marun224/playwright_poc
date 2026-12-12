# LeaseFlow Lite — guide for Claude (read this first in every session)

**Goal:** a Playwright (Python) test-automation POC. LeaseFlow Lite is a *deliberately minimal*
leasing web app that exists only as the automation target. Keep the app small; put effort into the
Playwright framework (page objects, fixtures, reports). Don't add app features unless they enable
a Playwright technique. Work happens in phases, roughly one session per day.

## Resume protocol (start of every session)
1. Read `docs/TRACKER.md` → "Current status" gives the phase, next task and blockers.
2. Read that phase in `docs/PLAN.md`.
3. Skim the end of `docs/COMMANDS.md` to see what was last run.
4. Tell the user in 2–3 lines where we are and what's next, then continue.

## Working rules (set by the user — must follow)
- **Phase gate:** when a phase meets the Definition of Done (PLAN §3), stop, give a demo checklist
  and **ask the user to confirm**. Start the next phase only after they confirm; record it in TRACKER.
- **Git:** never commit or push until the user explicitly says **"start"**.
- **Python venv:** always use the root `.venv` for installs, tests, linting and running the app.
- **Command log:** append every state-changing or run command to `docs/COMMANDS.md`
  (date + phase heading, `` `command` `` — purpose → result).
- **Tracker:** after each task update `docs/TRACKER.md` (checkbox, Current status, Completed log);
  dropped/postponed work goes to **Deferred** with a reason.
- **Questions:** ask in one batch, each with a default/recommendation, never one by one.
- Scope changes go into PLAN.md (bump the version line) before implementing.

## Stack
- App: FastAPI + SQLAlchemy 2 + Jinja2 + SQLite in `backend/` → http://localhost:8000 (`/docs`)
- Tests: Playwright for Python + pytest-playwright in `e2e/`; app tests (pytest) in `backend/tests/`
- Lint: ruff
- `LF_ENABLE_TEST_API=true` turns on `/api/test/reset` and `/api/test/seed` used by the tests.
- **`docs/APP_REFERENCE.md`** lists screens, test users, `data-testid`s, validation messages and API
  endpoints — use it when writing Playwright tests, and keep it updated when the app changes.
- App code map: `services.py` (all business rules/validation) · `routers/pages*.py` (HTML) ·
  `routers/api.py` (JSON) · `routers/test_api.py` · `calculation.py` · `seed.py` · `templates/` · `static/app.js`.

## Common commands (PowerShell, repo root)
```powershell
.\scripts\run-app.ps1        # uvicorn --reload on :8000
.\scripts\test-app.ps1       # ruff check + format check + backend\tests
.\scripts\test-e2e.ps1       # pytest e2e; profiles -Tag -Browser -Workers -Headed -Fast -Trace
                             # -Debug -DemoFailure -Report; other args pass through (-k, -m, -x)
```
- The e2e `base_url` fixture (`e2e/conftest.py`) starts its own uvicorn on a free port with a temp
  SQLite DB unless `E2E_START_SERVER=false`.
- `test-e2e.ps1` runs pytest from inside `e2e/`, so test paths are relative to `e2e/`
  (`.\scripts\test-e2e.ps1 tests/ui/test_login.py`). Imports in e2e code are from `e2e/` root
  (`from pages.customers_page import ...`, `from api.client import ApiClient`).
- E2E framework conventions (see README "Playwright framework"): arrange via `api` fixture, act via
  page objects, assert with `expect`; page objects never assert; DB reset before every test
  (`fresh_data` autouse); flash locators `flash.success` / `flash.error` are the message text only.
- Business fixtures in `e2e/tests/conftest.py`: `acme`, `golf`, `open_quote` (Q-00001, €559.17),
  `active_contract` (C-00001). Expected money values are hand-calculated (`data/lease_cases.py`) —
  double-check new ones against `app.calculation` before trusting a failure (two of mine were wrong).
- Ruff config is shared in the root `ruff.toml`.

## Known environment issues
- **Windows Application Control blocks SQLAlchemy's compiled `.pyd` files.** SQLAlchemy is installed
  as pure Python (`DISABLE_SQLALCHEMY_CEXT=1` + `--no-binary sqlalchemy`, see README). Re-apply after
  any SQLAlchemy upgrade. Other compiled deps (pydantic-core, greenlet, httptools, Playwright) load fine.
- The very first Playwright run after a browser install is slow (~30 s, Windows scanning); later runs ~4 s.
- Reports/artifacts go to `e2e/reports/` (`report.html`, `junit.xml`, `test-results/` = failed tests
  only; pytest-playwright empties `test-results/` at the start of every run). Recording trace+video
  costs ~30% run time; `-Fast` turns it off.
- The e2e uvicorn runs with `--timeout-keep-alive 300`: with the 5 s default the session-wide API
  client hit `read ECONNRESET` on slow (Firefox) runs.
