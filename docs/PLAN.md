# LeaseFlow Lite — Project Plan

> **Main goal: a Playwright test-automation proof of concept.**
> LeaseFlow Lite is a deliberately **minimal** vehicle-leasing web app (loosely inspired by leasing
> suites such as Sofico Miles — no third-party names, logos or screens). It exists only to give the
> Playwright framework a realistic target to automate. The app stays as small as possible; the
> effort goes into the **automation framework and test suite**.

- **Plan version:** v2.0 — 2026-12-06 (v1.0, the full 11-phase product, was dropped the same day at the user's request)
- **Progress:** [TRACKER.md](TRACKER.md) · **Commands log:** [COMMANDS.md](COMMANDS.md) · **Resume guide:** [../CLAUDE.md](../CLAUDE.md)

---

## 1. Scope

### The app (minimal, 5 screens)
| Screen | What it does | Playwright features it lets us practise |
|---|---|---|
| **Login** | Username/password, 2 users: `admin` (full access) and `viewer` (read-only) | Form fill, auth, storage state reuse, role-based visibility |
| **Dashboard** | Counts: customers, vehicles, quotes, active contracts | Assertions on text, navigation |
| **Customers** | List with search + pagination, create / edit / delete (confirm dialog), field validation | Tables, filters, dialogs, validation errors |
| **Vehicles** | List, create / edit / delete, **CSV import (upload)** and **CSV export (download)** | File upload, file download |
| **Quotes → Contracts** | Pick customer + vehicle, term and km/year → live monthly rental preview (small JS) → save quote → convert to contract → terminate contract | Dropdowns, dynamic content / auto-waiting, multi-step flow, state changes |

Plus a small **JSON REST API** (`/api/...`) for the same data, and a **test-support API**
(`POST /api/test/reset`, `POST /api/test/seed`) enabled only when `LF_ENABLE_TEST_API=true`,
so every test can start from a known state.

Every interactive element gets a stable `data-testid`.

### Out of scope (dropped from v1)
Invoicing, fleet services, end-of-contract, remarketing, portals/PWA, reports, PDFs, Postgres/Docker,
React/Node frontend, migrations, multi-company. Listed in TRACKER "Deferred".

### Lease calculation (kept tiny so tests can check exact numbers)
```
RV%        = base(term) − 2% for every full 5,000 km/year above 15,000   (min 10%)
             base: 24 m → 60%, 36 m → 50%, 48 m → 40%, 60 m → 30%
Residual   = price × RV%
Depreciation / month = (price − residual) / term
Interest / month     = (price + residual) / 2 × 5% / 12
Service / month      = km_per_year × €0.02 / 12
Monthly rental       = sum of the three, rounded half-up to 2 decimals (excl. VAT)
Allowed input: price > 0, term ∈ {24, 36, 48, 60}, 5,000 ≤ km/year ≤ 60,000
```
Example: price €30,000, 36 months, 20,000 km → RV 48% = €14,400 → 433.333 + 92.500 + 33.333 = 559.167 → **€559.17**
(components are summed unrounded; only the total is rounded).

---

## 2. Technical stack

| Part | Choice | Why |
|---|---|---|
| App backend | Python 3.12 · FastAPI · SQLAlchemy 2 | One language with the tests |
| App UI | Server-rendered **Jinja2** pages + plain CSS + a little vanilla JS | No Node build; simplest thing that still behaves like a real web app |
| Database | **SQLite** file (`leaseflow.db`), tables created on startup | No Docker or migrations needed |
| Auth | Signed session cookie (Starlette `SessionMiddleware`), 2 seeded users | Simple |
| Automation | **Playwright for Python** + `pytest-playwright` | Main deliverable |
| Framework pieces | Page Object Model, pytest fixtures, Faker test data, API client via Playwright `APIRequestContext` | |
| Reporting | `pytest-html` report, Playwright traces / screenshots / video on failure | |
| Execution | `pytest-xdist` parallel runs, pytest markers `smoke` / `regression` / `api`, Chromium + Firefox + WebKit | |
| App unit tests | pytest + FastAPI `TestClient` (small: calculation + API) | |
| Lint | ruff | |

One virtual environment at the repo root: `.venv` (app + tests).
App URL: `http://localhost:8000` (API docs at `/docs`).

### Repository layout
```
playwright_poc/
├── CLAUDE.md  README.md  .env.example  .gitignore
├── docs/                 PLAN.md TRACKER.md COMMANDS.md
├── backend/
│   ├── pyproject.toml
│   ├── app/
│   │   ├── main.py       # app factory, middleware, routers
│   │   ├── config.py db.py models.py auth.py
│   │   ├── calculation.py
│   │   ├── routers/      # pages.py api.py test_api.py
│   │   ├── templates/    # Jinja2 pages
│   │   └── static/       # app.css app.js
│   └── tests/            # unit + API tests for the app
├── e2e/                  # Playwright framework
│   ├── requirements.txt  pytest.ini  conftest.py
│   ├── pages/            # page objects
│   ├── api/              # API client helpers
│   ├── data/             # factories, sample CSV files
│   ├── tests/
│   │   ├── ui/           # UI tests by feature
│   │   └── api/          # API tests
│   └── reports/          # generated (git-ignored)
└── scripts/              # run-app.ps1  test-app.ps1  test-e2e.ps1
```

---

## 3. Definition of Done (every phase)
1. All phase tasks done, or moved to **Deferred** in TRACKER.md with a reason.
2. `ruff` clean, and all tests green **inside `.venv`**.
3. App started and a short demo checklist given to the user.
4. TRACKER.md and COMMANDS.md updated.
5. **Stop and ask the user to confirm** before the next phase. No git commits until the user says "start".

---

## 4. Phases

### Phase 0 — Setup
| ID | Task |
|---|---|
| P0.1 | `git init` + `.gitignore` (no commit) |
| P0.2 | Repo skeleton, README, `.env.example` |
| P0.3 | Root `.venv`, install app + test dependencies |
| P0.4 | FastAPI skeleton: config, SQLite engine, base template, `/health` page + `/api/health` |
| P0.5 | App test setup (pytest + TestClient) with a health test; ruff config |
| P0.6 | Playwright installed in `.venv` + Chromium; `e2e/` skeleton with one smoke test (open home page, check title) |
| P0.7 | PowerShell scripts: `run-app.ps1`, `test-app.ps1`, `test-e2e.ps1` |

**Done when:** the app runs on :8000, the app test and the Playwright smoke test pass.

### Phase 1 — Minimal app
| ID | Task |
|---|---|
| P1.1 | Models: User, Customer, Vehicle, Quote, Contract; seed 2 users and sample data on startup |
| P1.2 | Login / logout, session auth, `viewer` read-only (edit buttons hidden, write requests return 403) |
| P1.3 | Layout + navigation + dashboard counts |
| P1.4 | Customers: list (search, pagination), create/edit with validation, delete with confirm dialog |
| P1.5 | Vehicles: list, create/edit/delete, CSV import (upload) and CSV export (download) |
| P1.6 | Lease calculation module + unit tests (exact values from §1) |
| P1.7 | Quotes: form with live monthly preview (JS calls `/api/quotes/preview`), save, list; convert quote → contract; terminate contract |
| P1.8 | JSON REST API for customers / vehicles / quotes / contracts + test-support API (`reset`, `seed`) |
| P1.9 | `data-testid` on all interactive elements; app API tests |

**Done when:** every screen works by hand and app tests pass.

### Phase 2 — Playwright framework foundation
| ID | Task |
|---|---|
| P2.1 | `pytest.ini`, base URL from `.env`, markers (`smoke`, `regression`, `api`) |
| P2.2 | Fixtures: reset DB before each test via test API, logged-in `admin_page` / `viewer_page` using saved storage state |
| P2.3 | Page Object Model: `BasePage`, `LoginPage`, `DashboardPage`, `CustomersPage`, `CustomerFormPage`, `VehiclesPage`, `QuotesPage`, `ContractsPage` |
| P2.4 | Test data factories (Faker) + API helper to create data quickly |
| P2.5 | First tests: login (valid, invalid, logout), role visibility, customers CRUD |

### Phase 3 — Test suite coverage
| ID | Task |
|---|---|
| P3.1 | Customers: search, pagination, validation messages, delete confirm/cancel |
| P3.2 | Vehicles: CRUD, CSV upload (valid + invalid file), CSV download and file-content check |
| P3.3 | Quotes: live preview values (data-driven with `pytest.mark.parametrize`), save, convert to contract, terminate |
| P3.4 | End-to-end business flow: customer → vehicle → quote → contract → terminate |
| P3.5 | API tests with Playwright `APIRequestContext` (status codes, payloads, 401/403) |
| P3.6 | Network examples: wait for the preview API response; mock the preview API with `page.route` to test the error message |
| P3.7 | Viewer (read-only) negative tests |

### Phase 4 — Reporting & execution
| ID | Task |
|---|---|
| P4.1 | HTML report (`pytest-html`) saved under `e2e/reports/` |
| P4.2 | Trace, screenshot and video kept on failure; how to open a trace (`playwright show-trace`) |
| P4.3 | Parallel run with `pytest-xdist` (tests stay independent) |
| P4.4 | Cross-browser runs: Chromium, Firefox, WebKit |
| P4.5 | Run profiles in `test-e2e.ps1`: smoke / regression / api / headed / browser choice |
| P4.6 | Short "How to run & extend the tests" guide in README |

---

## 5. Risks & notes
- Tests must not depend on each other → reset via the test API before each test (or per worker when running in parallel).
- SQLite with parallel workers: one app server, the reset endpoint serialised; if it gets flaky, give each worker its own data prefix rather than resetting everything.
- Keep the app small: any new app feature must exist to enable a Playwright technique.
