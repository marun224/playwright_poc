# LeaseFlow Lite — Playwright automation POC

A deliberately minimal vehicle-leasing web app (FastAPI + Jinja2 + SQLite) used as the target
for a **Playwright for Python** test-automation framework.

- Plan: [docs/PLAN.md](docs/PLAN.md)
- Progress: [docs/TRACKER.md](docs/TRACKER.md)
- Command log: [docs/COMMANDS.md](docs/COMMANDS.md)

## Prerequisites
- Python 3.12 (Windows `py` launcher)

## First-time setup (PowerShell, repo root)

```powershell
Copy-Item .env.example .env
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install --upgrade pip
.\.venv\Scripts\python -m pip install -e "backend[dev]" -r e2e\requirements.txt
.\.venv\Scripts\python -m playwright install chromium firefox webkit
```

**Windows Application Control / Smart App Control:** this machine's policy blocks SQLAlchemy's
compiled `.pyd` files ("DLL load failed … An Application Control policy has blocked this file").
Reinstall SQLAlchemy as pure Python after the install above:

```powershell
$env:DISABLE_SQLALCHEMY_CEXT='1'; .\.venv\Scripts\python -m pip install --force-reinstall --no-deps --no-binary sqlalchemy "sqlalchemy==2.1.10"
```

## Daily use

```powershell
.\scripts\run-app.ps1     # app on http://localhost:8000 (API docs: /docs)
.\scripts\test-app.ps1    # ruff + app unit/API tests
.\scripts\test-e2e.ps1    # Playwright tests (options: see "How to run & extend the tests")
```

The Playwright suite starts its own app on a free port with a fresh temporary database, so it never
touches your dev data (`leaseflow.db`). Set `E2E_START_SERVER=false` in `.env` to test the app
running at `E2E_BASE_URL` instead. Server logs from test runs go to `e2e/reports/server-*.log`.

## Playwright framework (`e2e/`)

| Part | File(s) | What it does |
|---|---|---|
| Config | `pytest.ini`, `config.py` | markers (`smoke`, `regression`, `api`, `viewer`, `empty_db`), test users, known seed facts |
| App server | `conftest.py` → `base_url` | starts the app on a free port with a temp DB (per xdist worker) |
| Test data | `conftest.py` → `fresh_data` (autouse) | resets the DB to the sample data before **every** test; `@pytest.mark.empty_db` = users only |
| API client | `api/client.py` → fixtures `api`, `anon_api`, `api_as(user)` | fast setup through the JSON API (Playwright `APIRequestContext`) |
| Logged-in pages | `conftest.py` → `admin_page`, `viewer_page` | browser pages that reuse a saved login (storage state) — no UI login per test |
| Page objects | `pages/*.py` | one class per screen; locators from `data-testid`; actions return the next page |
| Factories | `data/factories.py` | `customer_data()`, `vehicle_data()` with unique Faker values |
| Tests | `tests/ui/`, `tests/api/` | tests assert with `expect(...)` |
| Reports | `pytest.ini` (addopts), `reporting.py` | HTML + JUnit report, trace/screenshot/video of failed tests |

App screens, test ids and messages: [docs/APP_REFERENCE.md](docs/APP_REFERENCE.md).

### Test inventory (170 tests)

| File | Tests | Playwright techniques |
|---|---|---|
| `ui/test_smoke.py` | 2 | navigation, title/URL assertions |
| `ui/test_login.py` | 8 | form fill, redirects with `next`, logout, flash messages |
| `ui/test_roles.py` | 8 | storage-state sessions, role-based visibility, HTTP status of `goto` |
| `ui/test_customers_crud.py` | 7 | CRUD, native `confirm()` dialog accept/dismiss |
| `ui/test_customers_list.py` | 20 | pagination, sorting, search (parametrised), validation messages, `aria-invalid` |
| `ui/test_vehicles.py` | 26 | select filters, **file download** (`expect_download`), **file upload** (disk + in-memory buffer), CSV round trip |
| `ui/test_quotes.py` | 14 | **data-driven** live preview (`LEASE_CASES`), auto-waiting on async UI, `option:checked` |
| `ui/test_contracts.py` | 7 | HTML `<dialog>` modal, focus, Escape key |
| `ui/test_network.py` | 7 | `expect_response`, request inspection, debounce check, `page.route` fulfill / abort / modify |
| `ui/test_viewer.py` | 8 | read-only checks, forged form posts via `page.request` |
| `ui/test_business_flow.py` | 1 | full lifecycle through the UI only |
| `api/test_api_auth.py` | 30 | `APIRequestContext`, 401/403 matrix over all endpoints |
| `api/test_api_customers_vehicles.py` | 16 | CRUD, pagination table, 404/409/422 bodies |
| `api/test_api_quotes_contracts.py` | 16 | data-driven calculation, lifecycle status codes |

Hand-calculated lease cases live in `e2e/data/lease_cases.py`; sample upload files in `e2e/data/csv/`.
`ui/test_report_demo.py` fails on purpose and only runs with `-DemoFailure` (not counted above).

A typical test:

```python
def test_delete_customer_after_confirm(admin_page: Page, api: ApiClient) -> None:
    customer = api.create_customer(customer_data())          # arrange via API (fast)
    customers = CustomersPage(admin_page).open_with(q=customer["name"])

    dialog_text = customers.delete(customer["name"], confirm=True)   # act via UI

    assert dialog_text == f"Delete customer {customer['name']}?"     # assert UI + API
    expect(customers.flash.success).to_have_text(f"Customer {customer['name']} deleted")
    assert api.find_customer(customer["name"]) is None
```

## How to run & extend the tests

### Running

`.\scripts\test-e2e.ps1` runs pytest from inside `e2e\`, so paths are relative to `e2e\`.
Options can be combined, and any pytest flag (`-k`, `-m`, `-x`, `-v`, `--slowmo 500` …) passes through.

| You want to… | Command | Time* |
|---|---|---|
| check the app is up | `.\scripts\test-e2e.ps1 -Tag smoke` | ~15 s |
| run everything | `.\scripts\test-e2e.ps1` | ~100 s |
| run everything faster | `.\scripts\test-e2e.ps1 -Workers 4` | ~70 s |
| fastest (no trace/video recording) | `.\scripts\test-e2e.ps1 -Workers 4 -Fast` | ~47 s |
| API tests only | `.\scripts\test-e2e.ps1 -Tag api` | |
| one browser / all browsers | `-Browser firefox` · `-Browser webkit` · `-Browser all -Workers 4` | all: ~5 min |
| one file / matching tests | `.\scripts\test-e2e.ps1 tests/ui/test_quotes.py` · `-k terminate` | |
| watch the browser | `-Headed` (add `--slowmo 500` to slow it down) | |
| step through a test | `-Debug` (Playwright Inspector; forces 1 worker) | |
| open the report afterwards | `-Report` | |
| see what a failure looks like | `.\scripts\test-e2e.ps1 -DemoFailure -k demo -Report` | |

\* measured on the dev machine (8 cores, Windows, Chromium unless stated).

Tags (`-Tag` = `-m` marker): `smoke`, `regression`, `api`, `viewer`. API-only tests do not use a
browser, so `-Browser all` runs them once and the UI tests three times.

### Reading the results (`e2e/reports/`, overwritten on every run)

| File | What |
|---|---|
| `report.html` | pytest-html report: result, test id, description (first docstring line), duration, run info. Failed rows contain the **screenshot**, the **video** and links to the **traces**. |
| `junit.xml` | JUnit XML for CI tools (artifact paths are `<property>` entries) |
| `test-results/<test>/` | only for **failed** tests: `test-failed-1.png`, `video.webm`, `trace-1.zip` (browser), `trace-2.zip` (API calls the test made) |
| `server-<worker>.log` | log of the app server started for the run |

Open a trace (timeline, DOM snapshot per step, network, console, source):

```powershell
.\.venv\Scripts\playwright show-trace e2e\reports\test-results\<test folder>\trace-1.zip
```

`-Trace` keeps the trace of every test, not only failed ones; `-Fast` records nothing.

### Writing a new test

1. **Arrange** data through the API (`api` fixture, `data/factories.py`), not the UI. The database
   is reset before every test; add `@pytest.mark.empty_db` to start with users only.
2. **Act** through a page object (`pages/`). New screen or element → add a `data-testid` to the
   template, a locator/method to the page object, and a line in `docs/APP_REFERENCE.md`.
3. **Assert** with `expect(...)` (auto-waits). Page objects never assert.
4. Mark it (`smoke` / `regression` / `api` / `viewer`) and give it a one-line docstring — it becomes
   the "Description" column in the report.
5. New expected money values: check them against `app.calculation.calculate` first.
6. Run it a few times, alone and with `-Workers 4`, before trusting it.

### Troubleshooting

| Symptom | Fix |
|---|---|
| `Executable doesn't exist … ms-playwright` | `.\.venv\Scripts\python -m playwright install chromium firefox webkit` |
| `DLL load failed … Application Control` | reinstall SQLAlchemy as pure Python (see setup above) |
| first run after a browser install is slow | normal on Windows (first-time scan); later runs are fast |
| test fails only with `-Workers` | each worker has its own server + DB, so it is timing under load: wait with `expect` / `expect_response`, never `wait_for_timeout` |

## Layout

| Folder | Contents |
|---|---|
| `backend/` | The app: FastAPI, Jinja2 templates, SQLite, app tests |
| `e2e/` | Playwright framework: page objects, fixtures, tests, reports |
| `scripts/` | PowerShell helpers |
| `docs/` | Plan, tracker, command log |
