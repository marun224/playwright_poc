"""Customer list behaviour: pagination, sorting, search, validation messages, business rules."""

import re
from typing import Any

import pytest
from playwright.sync_api import Page, expect

from api.client import ApiClient
from config import Seed
from data.factories import customer_data
from pages.customers_page import CustomerFormPage, CustomersPage

pytestmark = pytest.mark.regression


# ---------------------------------------------------------------- pagination & sorting


def test_first_page_shows_ten_customers_sorted_by_name(admin_page: Page) -> None:
    customers = CustomersPage(admin_page).open()

    expect(customers.rows).to_have_count(Seed.PAGE_SIZE)
    expect(customers.pagination_info).to_have_text("Page 1 of 2 · 12 customers")
    expect(customers.prev_button).to_have_count(0)
    names = customers.names.all_inner_texts()
    assert names == sorted(names)
    assert names[0] == Seed.FIRST_CUSTOMER


def test_next_and_previous_page(admin_page: Page) -> None:
    customers = CustomersPage(admin_page).open()

    customers.next_button.click()

    expect(admin_page).to_have_url(re.compile(r"page=2"))
    expect(customers.rows).to_have_count(Seed.CUSTOMER_COUNT - Seed.PAGE_SIZE)
    expect(customers.pagination_info).to_have_text("Page 2 of 2 · 12 customers")
    expect(customers.next_button).to_have_count(0)

    customers.prev_button.click()

    expect(customers.pagination_info).to_contain_text("Page 1 of 2")
    expect(customers.names.first).to_have_text(Seed.FIRST_CUSTOMER)


def test_new_customer_moves_into_sorted_position(admin_page: Page, api: ApiClient) -> None:
    api.create_customer(customer_data(name="Aaron Motors"))

    customers = CustomersPage(admin_page).open()

    expect(customers.names.first).to_have_text("Aaron Motors")
    expect(customers.pagination_info).to_have_text("Page 1 of 2 · 13 customers")


@pytest.mark.empty_db
def test_empty_list_message(admin_page: Page) -> None:
    customers = CustomersPage(admin_page).open()

    expect(customers.empty_message).to_have_text("No customers yet.")
    expect(customers.table).to_have_count(0)


# ---------------------------------------------------------------- search


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("Harbor", ["Blue Harbor Foods"]),  # part of the name
        ("harbor", ["Blue Harbor Foods"]),  # case-insensitive
        ("iris-soft.example", ["Iris Software"]),  # email
        ("Ghent", ["Cedar Consulting"]),  # city
        ("ar", ["Blue Harbor Foods", "Cedar Consulting", "Iris Software", "Kestrel Pharma"]),
    ],
    ids=["name", "case-insensitive", "email", "city", "several"],
)
def test_search(admin_page: Page, query: str, expected: list[str]) -> None:
    customers = CustomersPage(admin_page).open().search(query)

    expect(customers.names).to_have_text(expected)
    expect(customers.search_input).to_have_value(query)  # search box keeps the query


def test_search_without_results_and_clear(admin_page: Page) -> None:
    customers = CustomersPage(admin_page).open().search("zzz-no-match")

    expect(customers.empty_message).to_have_text("No customers match “zzz-no-match”.")

    customers.clear_search_link.click()

    expect(customers.rows).to_have_count(Seed.PAGE_SIZE)
    expect(customers.search_input).to_have_value("")


def test_search_by_pressing_enter(admin_page: Page) -> None:
    customers = CustomersPage(admin_page).open()

    customers.search_input.fill("Lumen")
    customers.search_input.press("Enter")

    expect(customers.names).to_have_text(["Lumen Design"])


# ---------------------------------------------------------------- validation


@pytest.mark.parametrize(
    ("override", "field", "message"),
    [
        ({"name": "A"}, "name", "Name must be 2-100 characters"),
        ({"email": "not-an-email"}, "email", "Enter a valid email address"),
        (
            {"email": "fleet@acme-logistics.example"},
            "email",
            "A customer with this email already exists",
        ),
        ({"phone": "call me"}, "phone", "Phone may contain only digits, spaces and + - ( )"),
        ({"city": "x" * 61}, "city", "City must be at most 60 characters"),
    ],
    ids=["short-name", "invalid-email", "duplicate-email", "invalid-phone", "long-city"],
)
def test_validation_message(
    admin_page: Page, override: dict[str, Any], field: str, message: str
) -> None:
    data = customer_data(**override)
    form = CustomersPage(admin_page).open().click_new().fill_from(data)

    form.save()

    form = CustomerFormPage(admin_page)
    expect(form.field_error(field)).to_have_text(message)
    expect(form.page.get_by_test_id(f"{field}-input")).to_have_value(data[field])  # value kept
    expect(form.page.locator(".error-text")).to_have_count(1)  # only that field is wrong


def test_correcting_errors_then_saving(admin_page: Page) -> None:
    data = customer_data()
    form = CustomersPage(admin_page).open().click_new().fill(name=data["name"], email="bad")
    form.save()
    form = CustomerFormPage(admin_page)
    expect(form.field_error("email")).to_be_visible()

    customers = form.fill(email=data["email"]).save()

    expect(customers.flash.success).to_have_text(f"Customer {data['name']} created")


def test_duplicate_email_check_is_case_insensitive(admin_page: Page) -> None:
    form = CustomersPage(admin_page).open().click_new()

    form.fill(name="Copy Cat", email="FLEET@Acme-Logistics.example").save()

    expect(CustomerFormPage(admin_page).field_error("email")).to_have_text(
        "A customer with this email already exists"
    )


# ---------------------------------------------------------------- business rule


def test_customer_with_quote_cannot_be_deleted(
    admin_page: Page, open_quote: dict[str, Any], acme: dict[str, Any]
) -> None:
    customers = CustomersPage(admin_page).open()

    customers.delete(acme["name"])

    expect(customers.flash.error).to_have_text("Customer has quotes and cannot be deleted")
    expect(customers.row(acme["name"])).to_have_count(1)


def test_quote_button_preselects_customer(admin_page: Page, acme: dict[str, Any]) -> None:
    customers = CustomersPage(admin_page).open()

    customers.row(acme["name"]).get_by_test_id("quote-customer-button").click()

    expect(admin_page).to_have_url(re.compile(rf"/quotes/new\?customer_id={acme['id']}$"))
    expect(admin_page.get_by_test_id("customer-select")).to_have_value(str(acme["id"]))
