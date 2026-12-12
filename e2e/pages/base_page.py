"""Base page object and shared page components.

Conventions for all page objects
- Locators are attributes built from data-testid (see docs/APP_REFERENCE.md).
- Actions are methods; an action that leads to another screen returns that screen's page object.
- Page objects do not assert. Tests assert with `expect(...)`, which waits and retries.
"""

import re
from typing import Self

from playwright.sync_api import Locator, Page


def exact(text: str) -> re.Pattern[str]:
    """Regex for an exact (trimmed) text match, for use with filter(has_text=...)."""
    return re.compile(rf"^\s*{re.escape(text)}\s*$")


class Header:
    """Top bar shown on every page when logged in."""

    def __init__(self, page: Page) -> None:
        self.page = page
        self.nav = page.get_by_test_id("main-nav")
        self.dashboard_link = page.get_by_test_id("nav-dashboard")
        self.customers_link = page.get_by_test_id("nav-customers")
        self.vehicles_link = page.get_by_test_id("nav-vehicles")
        self.quotes_link = page.get_by_test_id("nav-quotes")
        self.contracts_link = page.get_by_test_id("nav-contracts")
        self.user_name = page.get_by_test_id("user-name")
        self.user_role = page.get_by_test_id("user-role")
        self.logout_button = page.get_by_test_id("logout-button")

    def logout(self) -> None:
        self.logout_button.click()


class Flash:
    """Success / error messages shown at the top of the page after an action.

    `success` / `error` point at the message text only (the box also holds a × close button).
    """

    def __init__(self, page: Page) -> None:
        self.success_box = page.get_by_test_id("flash-success")
        self.error_box = page.get_by_test_id("flash-error")
        self.success = self.success_box.get_by_test_id("flash-message")
        self.error = self.error_box.get_by_test_id("flash-message")
        self.close_buttons = page.get_by_test_id("flash-close")


class BasePage:
    path = "/"

    def __init__(self, page: Page) -> None:
        self.page = page
        self.header = Header(page)
        self.flash = Flash(page)
        self.title = page.get_by_test_id("page-title")
        self.error_summary = page.get_by_test_id("form-error-summary")

    def open(self) -> Self:
        self.page.goto(self.path)
        return self

    def field_error(self, field: str) -> Locator:
        """Validation message under a form field, e.g. field_error("email")."""
        return self.page.get_by_test_id(f"{field.replace('_', '-')}-error")
