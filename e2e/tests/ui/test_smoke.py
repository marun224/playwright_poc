import re

import pytest
from playwright.sync_api import Page, expect


@pytest.mark.smoke
def test_home_redirects_to_login(page: Page) -> None:
    page.goto("/")

    expect(page).to_have_url(re.compile(r"/login\?next=/$"))
    expect(page).to_have_title(re.compile("LeaseFlow Lite"))
    expect(page.get_by_test_id("page-title")).to_have_text("Log in")


@pytest.mark.smoke
def test_health_page_reports_database_ok(page: Page) -> None:
    page.goto("/health")

    expect(page.get_by_test_id("health-db")).to_have_text("OK")
