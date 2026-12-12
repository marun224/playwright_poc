"""Root fixtures for the Playwright suite.

App under test
    By default every test session (and every xdist worker) starts its own LeaseFlow Lite server on a
    free port with a fresh temporary SQLite database, so tests never touch your dev data.
    Set E2E_START_SERVER=false to test an already running app at E2E_BASE_URL instead
    (that app must run with LF_ENABLE_TEST_API=true).

Fixtures you use in tests
    page          plain, logged-out page (from pytest-playwright)
    admin_page    page already logged in as admin   (saved storage state, no UI login)
    viewer_page   page already logged in as viewer
    api           ApiClient logged in as admin - fast data setup / API checks
    anon_api      ApiClient that is not logged in

Test data
    Before every test the database is reset to the sample data (12 customers, 6 vehicles).
    Mark a test with @pytest.mark.empty_db to start with users only.
"""

import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from dotenv import load_dotenv
from playwright.sync_api import APIRequestContext, BrowserContext, Page, Playwright

from api.client import ApiClient
from config import ADMIN, AUTH_DIR, REPO_ROOT, REPORTS_DIR, VIEWER, User

load_dotenv(REPO_ROOT / ".env")

# HTML report polish, --demo-failure option (see reporting.py)
pytest_plugins = ["reporting"]

WORKER = os.getenv("PYTEST_XDIST_WORKER", "main")


# ---------------------------------------------------------------- app server


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _wait_until_healthy(url: str, timeout_s: float = 30) -> None:
    deadline = time.monotonic() + timeout_s
    last_error: Exception | None = None
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(f"{url}/api/health", timeout=2) as resp:
                if resp.status == 200:
                    return
        except (urllib.error.URLError, ConnectionError) as exc:
            last_error = exc
        time.sleep(0.25)
    raise RuntimeError(f"App at {url} did not become healthy in {timeout_s}s: {last_error}")


@pytest.fixture(scope="session")
def base_url(tmp_path_factory: pytest.TempPathFactory) -> Iterator[str]:
    """URL of the app under test (overrides the base_url used by pytest-playwright)."""
    if os.getenv("E2E_START_SERVER", "true").lower() == "false":
        url = os.getenv("E2E_BASE_URL", "http://localhost:8000").rstrip("/")
        _wait_until_healthy(url, timeout_s=5)
        yield url
        return

    port = _free_port()
    db_file = tmp_path_factory.mktemp("db") / "e2e.db"
    env = {
        **os.environ,
        "LF_DATABASE_URL": f"sqlite:///{db_file.as_posix()}",
        "LF_ENABLE_TEST_API": "true",
        "LF_SECRET_KEY": "e2e-secret",
    }
    REPORTS_DIR.mkdir(exist_ok=True)
    log_file = (REPORTS_DIR / f"server-{WORKER}.log").open("w", encoding="utf-8")
    # --timeout-keep-alive: the session-wide API client keeps its connection open between tests.
    # With uvicorn's default (5 s) a slow test (e.g. on Firefox) lets the server close it just as
    # the client reuses it -> "read ECONNRESET" in fresh_data. Seen once in Phase 4.
    cmd = [
        sys.executable, "-m", "uvicorn", "app.main:app",
        "--app-dir", str(REPO_ROOT / "backend"),
        "--host", "127.0.0.1", "--port", str(port),
        "--timeout-keep-alive", "300",
    ]  # fmt: skip
    proc = subprocess.Popen(cmd, env=env, stdout=log_file, stderr=subprocess.STDOUT)
    url = f"http://127.0.0.1:{port}"
    try:
        _wait_until_healthy(url)
        yield url
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
        log_file.close()


# ---------------------------------------------------------------- API clients


@pytest.fixture(scope="session")
def _admin_request(playwright: Playwright, base_url: str) -> Iterator[APIRequestContext]:
    request = playwright.request.new_context(base_url=base_url)
    ApiClient(request).login(ADMIN.username, ADMIN.password)
    yield request
    request.dispose()


@pytest.fixture(scope="session")
def api(_admin_request: APIRequestContext) -> ApiClient:
    """API client logged in as admin (shared by the whole session)."""
    return ApiClient(_admin_request)


@pytest.fixture
def anon_api(playwright: Playwright, base_url: str) -> Iterator[ApiClient]:
    """API client without a session (for 401 checks and API login tests)."""
    request = playwright.request.new_context(base_url=base_url)
    yield ApiClient(request)
    request.dispose()


@pytest.fixture
def api_as(playwright: Playwright, base_url: str) -> Iterator[Callable[[User], ApiClient]]:
    """Factory: api_as(VIEWER) -> ApiClient logged in as that user."""
    contexts: list[APIRequestContext] = []

    def _make(user: User) -> ApiClient:
        request = playwright.request.new_context(base_url=base_url)
        contexts.append(request)
        client = ApiClient(request)
        client.login(user.username, user.password)
        return client

    yield _make
    for request in contexts:
        request.dispose()


# ---------------------------------------------------------------- test data


@pytest.fixture(autouse=True)
def fresh_data(request: pytest.FixtureRequest, api: ApiClient) -> None:
    """Reset the database before every test: sample data, or users only with @empty_db."""
    if request.node.get_closest_marker("empty_db"):
        api.reset()
    else:
        api.seed()


# ---------------------------------------------------------------- logged-in pages


def _storage_state(playwright: Playwright, base_url: str, user: User) -> Path:
    """Log in once via the API and save the session cookie for browser contexts to reuse."""
    AUTH_DIR.mkdir(exist_ok=True)
    path = AUTH_DIR / f"{user.username}-{WORKER}.json"
    request = playwright.request.new_context(base_url=base_url)
    try:
        ApiClient(request).login(user.username, user.password)
        request.storage_state(path=path)
    finally:
        request.dispose()
    return path


@pytest.fixture(scope="session")
def admin_storage_state(playwright: Playwright, base_url: str) -> Path:
    return _storage_state(playwright, base_url, ADMIN)


@pytest.fixture(scope="session")
def viewer_storage_state(playwright: Playwright, base_url: str) -> Path:
    return _storage_state(playwright, base_url, VIEWER)


@pytest.fixture
def admin_context(
    new_context: Callable[..., BrowserContext], admin_storage_state: Path
) -> BrowserContext:
    return new_context(storage_state=admin_storage_state)


@pytest.fixture
def admin_page(admin_context: BrowserContext) -> Page:
    """Page logged in as admin. Opens on about:blank - navigate with a page object."""
    return admin_context.new_page()


@pytest.fixture
def viewer_page(new_context: Callable[..., BrowserContext], viewer_storage_state: Path) -> Page:
    """Page logged in as the read-only viewer."""
    return new_context(storage_state=viewer_storage_state).new_page()
