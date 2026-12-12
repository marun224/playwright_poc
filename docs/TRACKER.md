# LeaseFlow Lite — Progress Tracker

> Where the project is. Update at the end of every task/session.
> Task details: [PLAN.md](PLAN.md) · Commands run: [COMMANDS.md](COMMANDS.md)

## ▶ Current status

| Field | Value |
|---|---|
| Last updated | 2026-12-06 |
| Current phase | **All planned phases (0–4) done and confirmed** |
| Next task | None planned. Options: CI pipeline (Deferred), more techniques, or `git` commit once the user says "start" |
| Git | Repo initialised on `main`, **no commits** (wait for the user to say "start") |
| Blockers | None |

Note: Windows Application Control blocks SQLAlchemy's compiled DLLs, so SQLAlchemy is installed as
pure Python (see README / CLAUDE.md "Known environment issues").

Legend: `[ ]` todo · `[~]` in progress · `[x]` done · `[-]` deferred

## Phase overview

| Phase | Name | Status | Confirmed by user |
|---|---|---|---|
| — | Planning (v1 → v2) | ✅ Done | v1 approved 2026-12-06; v2 approved 2026-12-06 |
| 0 | Setup | ✅ Done | Confirmed 2026-12-06 |
| 1 | Minimal app | ✅ Done | Confirmed 2026-12-06 |
| 2 | Playwright framework foundation | ✅ Done | Confirmed 2026-12-06 |
| 3 | Test suite coverage | ✅ Done | Confirmed 2026-12-06 |
| 4 | Reporting & execution | ✅ Done | Confirmed 2026-12-06 |

## Task checklist

### Phase 0 — Setup
- [x] P0.1 git init + .gitignore (no commit)
- [x] P0.2 Repo skeleton, README, .env.example
- [x] P0.3 Root .venv + install app & test deps
- [x] P0.4 FastAPI skeleton + SQLite + /health and /api/health
- [x] P0.5 App pytest + health test + ruff config
- [x] P0.6 Playwright + Chromium + e2e skeleton + smoke test
- [x] P0.7 Scripts: run-app, test-app, test-e2e

### Phase 1 — Minimal app
- [x] P1.1 Models + startup seed
- [x] P1.2 Login/logout, viewer read-only
- [x] P1.3 Layout, navigation, dashboard
- [x] P1.4 Customers screens
- [x] P1.5 Vehicles screens + CSV import/export
- [x] P1.6 Lease calculation + unit tests
- [x] P1.7 Quotes (live preview) → contracts → terminate
- [x] P1.8 JSON REST API + test-support API
- [x] P1.9 data-testid everywhere + app API tests

### Phase 2 — Playwright framework foundation
- [x] P2.1 pytest.ini, base URL, markers
- [x] P2.2 Fixtures: DB reset, admin/viewer storage state
- [x] P2.3 Page objects
- [x] P2.4 Faker factories + API data helper
- [x] P2.5 First tests: login, roles, customers CRUD

### Phase 3 — Test suite coverage
- [x] P3.1 Customers: search, pagination, validation, dialogs
- [x] P3.2 Vehicles: CRUD, CSV upload/download
- [x] P3.3 Quotes: parametrised preview, save, convert, terminate
- [x] P3.4 End-to-end business flow
- [x] P3.5 API tests (APIRequestContext)
- [x] P3.6 Network wait + route mocking
- [x] P3.7 Viewer negative tests

### Phase 4 — Reporting & execution
- [x] P4.1 pytest-html report
- [x] P4.2 Trace/screenshot/video on failure
- [x] P4.3 Parallel with xdist
- [x] P4.4 Cross-browser
- [x] P4.5 Run profiles in test-e2e.ps1
- [x] P4.6 How-to-run guide

## ✅ Completed (log)

| Date | ID | Note |
|---|---|---|
| 2026-12-06 | PLAN v1 | Questions answered (all defaults); PLAN/TRACKER/COMMANDS/CLAUDE.md created |
| 2026-12-06 | P0.1 | `git init`, branch `main`, `.gitignore` |
| 2026-12-06 | P0.2 | Folders, README, `.env.example` |
| 2026-12-06 | PLAN v2 | User cut scope: minimal app, Playwright automation is the main goal |
| 2026-12-06 | P0.3 | v2 deps installed; SQLAlchemy reinstalled as pure Python (Application Control) |
| 2026-12-06 | P0.4 | `create_app(settings)` factory, SQLite `Database` class, `/`, `/health`, `/api/health`, base template + CSS |
| 2026-12-06 | P0.5 | `backend/tests` with per-test temp DB fixture; 3 tests pass; shared root `ruff.toml` |
| 2026-12-06 | P0.6 | `e2e/` with pytest.ini (markers), `base_url` fixture that starts its own server + temp DB; 2 smoke tests pass |
| 2026-12-06 | P0.7 | `scripts/run-app.ps1`, `test-app.ps1`, `test-e2e.ps1` |
| 2026-12-06 | P1.1 | Models (User, Customer, Vehicle, Quote, Contract), `Money` column type (Decimal stored as text), seed: 2 users + 12 customers + 6 vehicles |
| 2026-12-06 | P1.2 | Session login/logout (PBKDF2 hashes), `admin` / `viewer` roles, 401/403 handling, safe `next` redirect |
| 2026-12-06 | P1.3 | Layout with nav, user box, flash messages; dashboard tiles |
| 2026-12-06 | P1.4 | Customers: search, pagination (10/page), create/edit with validation, delete with native confirm |
| 2026-12-06 | P1.5 | Vehicles: fuel filter, CRUD, CSV export (download) and import (upload, row-level errors) |
| 2026-12-06 | P1.6 | `calculation.py` + 18 unit tests (plan example €559.17) |
| 2026-12-06 | P1.7 | Quote form with live preview (debounced fetch), quote detail, convert → contract, terminate via `<dialog>` |
| 2026-12-06 | P1.8 | JSON API for all entities + `/api/test/reset` and `/api/test/seed` |
| 2026-12-06 | P1.9 | `data-testid` on all elements, `docs/APP_REFERENCE.md`; 84 app tests pass; e2e smoke updated (2 pass) |
| 2026-12-06 | P2.1 | `e2e/pytest.ini` (importlib mode, markers smoke/regression/api/viewer/empty_db), `e2e/config.py` (users, seed facts) |
| 2026-12-06 | P2.2 | Fixtures: `api` / `anon_api` / `api_as`, autouse `fresh_data` (seed before every test), `admin_page` / `viewer_page` via saved storage state |
| 2026-12-06 | P2.3 | Page objects for all screens: Base (Header, Flash), Login, Dashboard, Customers(+Form), Vehicles(+Form, Import), Quotes(+New, Detail), Contracts(+Detail) |
| 2026-12-06 | P2.4 | `data/factories.py` (Faker, unique values), `api/client.py` (ApiClient on APIRequestContext) |
| 2026-12-06 | P2.5 | 23 new tests: login (7), roles (8), customers CRUD (7) + smoke (2) → 25 pass, stable over 3 runs incl. `-n 2` |
| 2026-12-06 | P3.1 | `test_customers_list.py` (20): pagination, sorting, search, validation, delete conflict |
| 2026-12-06 | P3.2 | `test_vehicles.py` (26): CRUD, fuel filter, CSV download, CSV upload (disk/buffer/bad files), round trip |
| 2026-12-06 | P3.3 | `test_quotes.py` (14) data-driven preview from `data/lease_cases.py`; `test_contracts.py` (7) `<dialog>` |
| 2026-12-06 | P3.4 | `test_business_flow.py`: full lifecycle UI-only |
| 2026-12-06 | P3.5 | `tests/api/` (62): auth/permission matrix, CRUD, pagination, 404/409/422, calculation |
| 2026-12-06 | P3.6 | `test_network.py` (7): expect_response, debounce, route fulfill/abort/continue |
| 2026-12-06 | P3.7 | `test_viewer.py` (8) + viewer API matrix; suite = 170 tests, stable (2 serial runs + `-n 4`) |
| 2026-12-06 | BUG | Tests found a real app bug: `[hidden]` preview panels still visible (CSS `display:grid` overrode it) → fixed in `app.css` |
| 2026-12-06 | P4.1 | `pytest.ini` writes `reports/report.html` (self-contained) + `junit.xml`; `reporting.py`: title, run info, Description column from docstrings |
| 2026-12-06 | P4.2 | Trace/screenshot/video recorded, kept only for failed tests in `reports/test-results/`, attached to the report; opt-in `test_report_demo.py` (`--demo-failure`) |
| 2026-12-06 | P4.3 | xdist measured: serial 99 s, `-n 4` 71 s, `-n 4` without recording 47 s; 4 workers recommended |
| 2026-12-06 | P4.4 | Firefox + WebKit installed; whole suite passes on all three browsers. Fixed infra flake: uvicorn keep-alive 5 s → `read ECONNRESET` (now 300 s) |
| 2026-12-06 | P4.5 | `test-e2e.ps1` switches: `-Tag -Browser -Workers -Headed -Fast -Trace -Debug -DemoFailure -Report` |
| 2026-12-06 | P4.6 | README "How to run & extend the tests" (run table, reading results, show-trace, writing a test, troubleshooting) |

## ⏸ Deferred

| Date | Item | Reason | Revisit |
|---|---|---|---|
| 2026-12-06 | Full v1 product: invoicing, fleet services, end-of-contract, remarketing, portals/PWA, reports, PDFs | Not needed for a Playwright POC (user decision) | Only if the user asks |
| 2026-12-06 | React/TypeScript frontend, PostgreSQL/Docker, Alembic migrations, mypy | Replaced by Jinja2 + SQLite to keep the app minimal | Only if the user asks |
| 2026-12-06 | CI pipeline (e.g. GitHub Actions) | No remote repo yet | After Phase 4 |

## 🗒 Session log

| Date | Phase | Summary | Next step |
|---|---|---|---|
| 2026-12-06 | Planning | Checked environment (Python 3.12.10, Node 24.19, Docker 29.8). All defaults accepted; wrote v1 docs. | Approve plan |
| 2026-12-06 | 0 | P0.1–P0.2 done; venv created; dependency install stopped by user. Plan cut to v2 (minimal app + Playwright focus); docs, pyproject, requirements updated. | User approves v2 → finish P0.3 |
| 2026-12-06 | 0 | v2 approved. P0.3–P0.7 done: app skeleton, app tests (3), Playwright smoke tests (2), scripts. Worked around Application Control blocking SQLAlchemy DLLs. Phase 0 complete. | User confirms Phase 0 → start Phase 1 (P1.1) |
| 2026-12-06 | 1 | Phase 0 confirmed. Built the whole minimal app (P1.1–P1.9): 5 screens, JSON API, test API, 84 app tests. Checked by hand in the browser (login, live preview €559.17, convert, terminate dialog + validation). | User confirms Phase 1 → start Phase 2 (P2.1) |
| 2026-12-06 | 2 | Phase 1 confirmed. Built the Playwright framework (P2.1–P2.5) and first 23 tests. Fixed flash locators (message text excludes ×). `test-e2e.ps1` now runs from `e2e/`. | User confirms Phase 2 → start Phase 3 (P3.1) |
| 2026-12-06 | 3 | Phase 2 confirmed. Wrote 145 new tests (P3.1–P3.7) → 170 total. Found + fixed an app CSS bug (`hidden` ignored). Corrected 3 wrong hand-calculated expectations in tests. | User confirms Phase 3 → start Phase 4 (P4.1) |
| 2026-12-06 | 4 | Phase 3 confirmed. P4.1–P4.6: HTML/JUnit reports, failure artifacts (trace/screenshot/video), xdist timings, Firefox + WebKit (398 passed on 3 browsers), script switches, README guide. Fixed keep-alive ECONNRESET flake in the test server. | Phase 4 confirmed 2026-12-06. Next: user picks CI, more techniques, or says "start" to commit |
