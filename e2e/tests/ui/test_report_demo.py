"""A test that fails ON PURPOSE, to show what a failure looks like in the HTML report.

Not part of normal runs (deselected). Run it with:
    .\\scripts\\test-e2e.ps1 -DemoFailure
Then open e2e/reports/report.html: the failed row has the screenshot, the video and a link to
trace.zip. Open the trace with:
    .\\.venv\\Scripts\\playwright show-trace e2e\\reports\\test-results\\<test folder>\\trace.zip
"""

import pytest
from playwright.sync_api import Page, expect

from pages.customers_page import CustomersPage

pytestmark = pytest.mark.demo_failure


def test_demo_failure_shows_artifacts(admin_page: Page) -> None:
    """Fails on purpose: expects a customer that does not exist."""
    customers = CustomersPage(admin_page).open().search("Acme")

    expect(customers.row("Acme Logistics")).to_be_visible()
    expect(customers.row("No Such Customer Ltd"), "demo failure").to_be_visible(timeout=2_000)
