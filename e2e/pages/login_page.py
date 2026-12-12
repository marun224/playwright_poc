from urllib.parse import quote

from playwright.sync_api import Page

from pages.base_page import BasePage
from pages.dashboard_page import DashboardPage


class LoginPage(BasePage):
    path = "/login"

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.username_input = page.get_by_test_id("username-input")
        self.password_input = page.get_by_test_id("password-input")
        self.login_button = page.get_by_test_id("login-button")
        self.login_error = page.get_by_test_id("login-error")

    def open_with_next(self, next_path: str) -> "LoginPage":
        self.page.goto(f"{self.path}?next={quote(next_path)}")
        return self

    def login(self, username: str, password: str) -> DashboardPage:
        """Fill in and submit the form. Returns the dashboard (the usual landing page)."""
        self.username_input.fill(username)
        self.password_input.fill(password)
        self.login_button.click()
        return DashboardPage(self.page)
