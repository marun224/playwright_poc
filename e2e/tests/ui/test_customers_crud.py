"""Customer create / edit / delete through the UI (data set up via the API where possible)."""

import pytest
from playwright.sync_api import Page, expect

from api.client import ApiClient
from data.factories import customer_data
from pages.customers_page import CustomerFormPage, CustomersPage


@pytest.mark.smoke
def test_create_customer(admin_page: Page, api: ApiClient) -> None:
    customer = customer_data()

    customers = CustomersPage(admin_page).open().click_new().fill_from(customer).save()

    expect(customers.flash.success).to_have_text(f"Customer {customer['name']} created")
    customers.search(customer["name"])
    row = customers.row(customer["name"])
    expect(row).to_have_count(1)
    expect(row.get_by_test_id("customer-email")).to_have_text(customer["email"])
    expect(row.get_by_test_id("customer-city")).to_have_text(customer["city"])
    # double-check through the API that it was really stored
    assert api.find_customer(customer["name"]) is not None


@pytest.mark.regression
def test_create_customer_with_only_required_fields(admin_page: Page) -> None:
    customer = customer_data()

    customers = (
        CustomersPage(admin_page)
        .open()
        .click_new()
        .fill(name=customer["name"], email=customer["email"])
        .save()
    )

    expect(customers.flash.success).to_be_visible()


@pytest.mark.regression
def test_empty_form_shows_required_errors(admin_page: Page) -> None:
    form = CustomersPage(admin_page).open().click_new()

    form.save()

    form = CustomerFormPage(admin_page)
    expect(form.error_summary).to_have_text("Please correct the errors below.")
    expect(form.field_error("name")).to_have_text("Name is required")
    expect(form.field_error("email")).to_have_text("Email is required")
    expect(form.name_input).to_have_attribute("aria-invalid", "true")


@pytest.mark.regression
def test_edit_customer(admin_page: Page, api: ApiClient) -> None:
    original = api.create_customer(customer_data())
    new_city = "Bruges"

    customers = CustomersPage(admin_page).open_with(q=original["name"])
    form = customers.edit(original["name"])
    expect(form.title).to_have_text("Edit customer")
    expect(form.email_input).to_have_value(original["email"])  # form is pre-filled
    customers = form.fill(city=new_city).save()

    expect(customers.flash.success).to_have_text(f"Customer {original['name']} updated")
    assert api.get_customer(original["id"])["city"] == new_city


@pytest.mark.regression
def test_cancel_edit_keeps_old_values(admin_page: Page, api: ApiClient) -> None:
    original = api.create_customer(customer_data())

    form = CustomersPage(admin_page).open_with(q=original["name"]).edit(original["name"])
    form.fill(name="Should Not Be Saved").cancel()

    assert api.get_customer(original["id"])["name"] == original["name"]


@pytest.mark.smoke
def test_delete_customer_after_confirm(admin_page: Page, api: ApiClient) -> None:
    customer = api.create_customer(customer_data())
    customers = CustomersPage(admin_page).open_with(q=customer["name"])

    dialog_text = customers.delete(customer["name"], confirm=True)

    assert dialog_text == f"Delete customer {customer['name']}?"
    expect(customers.flash.success).to_have_text(f"Customer {customer['name']} deleted")
    expect(customers.row(customer["name"])).to_have_count(0)
    assert api.find_customer(customer["name"]) is None


@pytest.mark.regression
def test_dismissing_delete_dialog_keeps_customer(admin_page: Page, api: ApiClient) -> None:
    customer = api.create_customer(customer_data())
    customers = CustomersPage(admin_page).open_with(q=customer["name"])

    customers.delete(customer["name"], confirm=False)

    expect(customers.row(customer["name"])).to_have_count(1)
    expect(customers.flash.success).to_have_count(0)
    assert api.find_customer(customer["name"]) is not None
