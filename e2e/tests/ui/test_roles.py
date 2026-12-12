"""What admin and viewer can see and do. Uses saved storage state (no UI login)."""

import pytest
from playwright.sync_api import Page, expect

from config import ADMIN, VIEWER
from pages.customers_page import CustomersPage
from pages.dashboard_page import DashboardPage
from pages.vehicles_page import VehiclesPage

NAV_LINKS = ["Dashboard", "Customers", "Vehicles", "Quotes", "Contracts"]


@pytest.mark.smoke
def test_admin_session_from_storage_state(admin_page: Page) -> None:
    dashboard = DashboardPage(admin_page).open()

    expect(dashboard.header.user_name).to_have_text(ADMIN.full_name)
    expect(dashboard.header.nav.get_by_role("link")).to_have_text(NAV_LINKS)


@pytest.mark.smoke
@pytest.mark.viewer
def test_viewer_session_from_storage_state(viewer_page: Page) -> None:
    dashboard = DashboardPage(viewer_page).open()

    expect(dashboard.header.user_role).to_have_text(VIEWER.role)
    expect(dashboard.header.nav.get_by_role("link")).to_have_text(NAV_LINKS)


@pytest.mark.regression
def test_admin_sees_write_actions(admin_page: Page) -> None:
    customers = CustomersPage(admin_page).open()

    expect(customers.new_button).to_be_visible()
    expect(customers.rows.first.get_by_test_id("edit-customer-button")).to_be_visible()
    expect(customers.rows.first.get_by_test_id("delete-customer-button")).to_be_visible()
    expect(DashboardPage(admin_page).open().new_quote_button).to_be_visible()


@pytest.mark.regression
@pytest.mark.viewer
def test_viewer_sees_no_write_actions(viewer_page: Page) -> None:
    customers = CustomersPage(viewer_page).open()
    expect(customers.rows).to_have_count(10)  # data is visible ...
    expect(customers.new_button).to_have_count(0)  # ... but no write buttons
    expect(viewer_page.get_by_test_id("edit-customer-button")).to_have_count(0)
    expect(viewer_page.get_by_test_id("delete-customer-button")).to_have_count(0)

    vehicles = VehiclesPage(viewer_page).open()
    expect(vehicles.export_button).to_be_visible()  # read-only export is allowed
    expect(vehicles.new_button).to_have_count(0)
    expect(vehicles.import_button).to_have_count(0)

    expect(DashboardPage(viewer_page).open().new_quote_button).to_have_count(0)


@pytest.mark.regression
@pytest.mark.viewer
@pytest.mark.parametrize(
    "path", ["/customers/new", "/vehicles/new", "/vehicles/import", "/quotes/new"]
)
def test_viewer_gets_access_denied_on_admin_urls(viewer_page: Page, path: str) -> None:
    response = viewer_page.goto(path)

    assert response is not None and response.status == 403
    expect(viewer_page.get_by_test_id("page-title")).to_have_text("Access denied")
    expect(viewer_page.get_by_test_id("error-message")).to_have_text(
        "You do not have permission to do this"
    )
