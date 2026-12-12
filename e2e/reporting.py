"""pytest plugin for the HTML report (loaded from conftest.py via `pytest_plugins`).

What ends up in e2e/reports/ after a run
    report.html      pytest-html report (self-contained: screenshots and videos are embedded)
    junit.xml        JUnit XML for CI tools
    test-results/    Playwright artifacts of FAILED tests only: trace.zip, screenshot, video
                     (pytest-playwright attaches them to the HTML report automatically)
    server-*.log     log of the app server started for the run (one per xdist worker)

This module only adds polish: report title, run info in the "Environment" table, a "Description"
column filled from test docstrings, and the opt-in demo failure (`--demo-failure`).
"""

import os
from collections.abc import Generator
from html import escape
from typing import Any

import pytest
from pytest_metadata.plugin import metadata_key

# Environment entries pytest-metadata adds by default that are just noise in this report.
_NOISY_METADATA = ("Packages", "Plugins", "JAVA_HOME")


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--demo-failure",
        action="store_true",
        default=False,
        help="also run tests marked demo_failure (they fail on purpose to show the artifacts)",
    )


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line(
        "markers", "demo_failure: fails on purpose; only runs with --demo-failure"
    )
    metadata = config.stash.get(metadata_key, None)
    if metadata is None:
        return
    for key in _NOISY_METADATA:
        metadata.pop(key, None)
    workers = getattr(config.option, "numprocesses", None)
    start_server = os.getenv("E2E_START_SERVER", "true").lower() != "false"
    metadata.update(
        {
            "Browsers": ", ".join(config.option.browser or ["chromium"]),
            "Headed": "yes" if config.option.headed else "no",
            "Workers": str(workers) if workers else "1 (no xdist)",
            "App under test": "started by the suite (temp DB)"
            if start_server
            else os.getenv("E2E_BASE_URL", "http://localhost:8000"),
        }
    )


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    if config.getoption("--demo-failure"):
        return
    selected, deselected = [], []
    for item in items:
        (deselected if item.get_closest_marker("demo_failure") else selected).append(item)
    if deselected:
        config.hook.pytest_deselected(items=deselected)
        items[:] = selected


# ---------------------------------------------------------------- pytest-html hooks


@pytest.hookimpl(optionalhook=True)
def pytest_html_report_title(report: Any) -> None:
    report.title = "LeaseFlow Lite — Playwright test report"


@pytest.hookimpl(optionalhook=True)
def pytest_html_results_table_header(cells: list[str]) -> None:
    cells.insert(2, "<th>Description</th>")


@pytest.hookimpl(optionalhook=True)
def pytest_html_results_table_row(report: pytest.TestReport, cells: list[str]) -> None:
    cells.insert(2, f"<td>{escape(getattr(report, 'description', ''))}</td>")


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item) -> Generator[None, Any, None]:
    outcome = yield
    report = outcome.get_result()
    doc = getattr(getattr(item, "function", None), "__doc__", None) or ""
    report.description = doc.strip().splitlines()[0] if doc.strip() else ""
