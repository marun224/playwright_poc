"""Login / logout through the real login form (no saved storage state here)."""

import re

import pytest
from playwright.sync_api import Page, expect

from config import ADMIN, VIEWER, User
from pages.customers_page import CustomersPage
from pages.login_page import LoginPage


@pytest.mark.smoke
@pytest.mark.parametrize("user", [ADMIN, VIEWER], ids=lambda u: u.username)
def test_valid_login_shows_dashboard(page: Page, user: User) -> None:
    dashboard = LoginPage(page).open().login(user.username, user.password)

    expect(page).to_have_url(re.compile(r"/$"))
    expect(dashboard.title).to_have_text("Dashboard")
    expect(dashboard.flash.success).to_contain_text(f"Welcome, {user.full_name}")
    expect(dashboard.header.user_name).to_have_text(user.full_name)
    expect(dashboard.header.user_role).to_have_text(user.role)


@pytest.mark.regression
def test_wrong_password_shows_error_and_keeps_username(page: Page) -> None:
    login = LoginPage(page).open()

    login.login(ADMIN.username, "wrong-password")

    expect(login.login_error).to_have_text("Invalid username or password")
    expect(login.username_input).to_have_value(ADMIN.username)
    expect(login.password_input).to_have_value("")
    expect(login.header.nav).to_be_hidden()


@pytest.mark.regression
def test_unknown_user_shows_same_error(page: Page) -> None:
    login = LoginPage(page).open()

    login.login("nobody", "whatever")

    expect(login.login_error).to_have_text("Invalid username or password")


@pytest.mark.regression
def test_empty_form_shows_field_errors(page: Page) -> None:
    login = LoginPage(page).open()

    login.login("", "")

    expect(login.field_error("username")).to_have_text("Username is required")
    expect(login.field_error("password")).to_have_text("Password is required")
    expect(login.login_error).to_be_hidden()


@pytest.mark.regression
def test_protected_page_redirects_to_login_and_back(page: Page) -> None:
    page.goto("/customers")

    expect(page).to_have_url(re.compile(r"/login\?next=/customers$"))
    LoginPage(page).login(ADMIN.username, ADMIN.password)

    expect(page).to_have_url(re.compile(r"/customers$"))
    expect(CustomersPage(page).title).to_have_text("Customers")


@pytest.mark.smoke
def test_logout_ends_the_session(page: Page) -> None:
    dashboard = LoginPage(page).open().login(ADMIN.username, ADMIN.password)

    dashboard.header.logout()

    login = LoginPage(page)
    expect(page).to_have_url(re.compile(r"/login$"))
    expect(login.flash.success).to_have_text("You have been logged out")
    page.goto("/")
    expect(page).to_have_url(re.compile(r"/login\?next=/$"))


@pytest.mark.regression
def test_flash_message_can_be_closed(page: Page) -> None:
    dashboard = LoginPage(page).open().login(ADMIN.username, ADMIN.password)
    expect(dashboard.flash.success).to_be_visible()

    dashboard.flash.close_buttons.first.click()

    expect(dashboard.flash.success_box).to_have_count(0)
