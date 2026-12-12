"""Quote form (live preview, validation), quote detail, list filter, convert to contract."""

import re
from typing import Any

import pytest
from playwright.sync_api import Page, expect

from api.client import ApiClient
from config import Seed
from data.lease_cases import LEASE_CASES, LeaseCase, euro
from pages.contracts_page import ContractDetailPage
from pages.dashboard_page import DashboardPage
from pages.quotes_page import NewQuotePage, QuoteDetailPage, QuotesPage

pytestmark = pytest.mark.regression


# ---------------------------------------------------------------- live preview (data-driven)


@pytest.mark.parametrize("case", LEASE_CASES, ids=lambda c: c.id)
def test_live_preview_values(admin_page: Page, case: LeaseCase) -> None:
    quote = NewQuotePage(admin_page).open()

    quote.fill(vehicle=case.vehicle, term_months=case.term_months, km_per_year=case.km_per_year)

    # expect() retries until the debounced API call has updated the panel
    expect(quote.preview_monthly).to_have_text(euro(case.monthly))
    expect(quote.preview_rv).to_have_text(case.rv_percent)
    expect(quote.preview_residual).to_have_text(euro(case.residual))
    expect(quote.preview_depreciation).to_have_text(euro(case.depreciation))
    expect(quote.preview_interest).to_have_text(euro(case.interest))
    expect(quote.preview_service).to_have_text(euro(case.service))


def test_preview_placeholder_until_vehicle_chosen(admin_page: Page) -> None:
    quote = NewQuotePage(admin_page).open()

    expect(quote.preview_placeholder).to_have_text("Select a vehicle to see the monthly rental.")
    expect(quote.preview_result).to_be_hidden()

    quote.choose_vehicle("Volkswagen Golf")
    expect(quote.preview_result).to_be_visible()
    expect(quote.preview_placeholder).to_be_hidden()

    quote.vehicle_select.select_option("")  # back to "Select a vehicle"
    expect(quote.preview_placeholder).to_be_visible()


def test_preview_updates_when_inputs_change(admin_page: Page) -> None:
    quote = NewQuotePage(admin_page).open().fill(vehicle="Volkswagen Golf", term_months=36)
    expect(quote.preview_monthly).to_have_text("€559.17")

    quote.choose_term(24)
    expect(quote.preview_rv).to_have_text("58")  # 60% base - 2% for 20,000 km

    quote.set_km(15000)
    expect(quote.preview_rv).to_have_text("60")


def test_preview_shows_server_validation_error(admin_page: Page) -> None:
    quote = NewQuotePage(admin_page).open().fill(vehicle="Volkswagen Golf")

    quote.set_km(70000)

    expect(quote.preview_error).to_have_text("Km per year must be between 5,000 and 60,000")
    expect(quote.preview_result).to_be_hidden()


# ---------------------------------------------------------------- form validation & save


def test_empty_quote_form_shows_errors(admin_page: Page) -> None:
    quote = NewQuotePage(admin_page).open()

    quote.save()

    quote = NewQuotePage(admin_page)
    expect(quote.error_summary).to_be_visible()
    expect(quote.field_error("customer_id")).to_have_text("Select a customer")
    expect(quote.field_error("vehicle_id")).to_have_text("Select a vehicle")
    expect(quote.field_error("km_per_year")).to_have_count(0)  # default 20,000 is valid


def test_km_out_of_range_is_rejected_and_inputs_kept(admin_page: Page) -> None:
    quote = NewQuotePage(admin_page).open()
    quote.fill(
        customer=Seed.FIRST_CUSTOMER, vehicle="Tesla Model 3", term_months=48, km_per_year=4000
    )

    quote.save()

    quote = NewQuotePage(admin_page)
    expect(quote.field_error("km_per_year")).to_have_text(
        "Km per year must be between 5,000 and 60,000"
    )
    expect(quote.customer_select.locator("option:checked")).to_have_text(Seed.FIRST_CUSTOMER)
    expect(quote.term_select).to_have_value("48")
    expect(quote.km_input).to_have_value("4000")


def test_save_quote_shows_detail(admin_page: Page) -> None:
    quote = NewQuotePage(admin_page).open()
    quote.fill(
        customer=Seed.FIRST_CUSTOMER, vehicle="Volkswagen Golf", term_months=36, km_per_year=20000
    )

    detail = quote.save()

    expect(admin_page).to_have_url(re.compile(r"/quotes/\d+$"))
    expect(detail.flash.success).to_have_text("Quote Q-00001 created")
    expect(detail.number).to_have_text("Q-00001")
    expect(detail.status).to_have_text("Open")
    expect(detail.customer).to_have_text(Seed.FIRST_CUSTOMER)
    expect(detail.vehicle).to_have_text(Seed.GOLF)
    expect(detail.price).to_have_text("€30,000.00")
    expect(detail.term).to_have_text("36 months")
    expect(detail.km).to_have_text("20,000")
    expect(detail.monthly).to_have_text("€559.17")
    expect(detail.convert_button).to_be_visible()


# ---------------------------------------------------------------- list & convert


def test_quote_list_and_status_filter(
    admin_page: Page, api: ApiClient, acme: dict[str, Any], golf: dict[str, Any]
) -> None:
    q1 = api.create_quote(acme["id"], golf["id"])
    q2 = api.create_quote(acme["id"], golf["id"], term_months=60)
    api.convert_quote(q1["id"])

    quotes = QuotesPage(admin_page).open()
    expect(quotes.rows.get_by_test_id("quote-number")).to_have_text(
        ["Q-00002", "Q-00001"]
    )  # newest first

    quotes.filter_by_status("Open")
    expect(quotes.rows.get_by_test_id("quote-number")).to_have_text([q2["number"]])

    quotes.filter_by_status("Converted")
    expect(quotes.rows.get_by_test_id("quote-number")).to_have_text([q1["number"]])
    expect(quotes.row(q1["number"]).get_by_test_id("status-badge")).to_have_text("Converted")


def test_convert_quote_to_contract(admin_page: Page, open_quote: dict[str, Any]) -> None:
    detail = QuoteDetailPage(admin_page).open_id(open_quote["id"])

    contract = detail.convert()

    expect(admin_page).to_have_url(re.compile(r"/contracts/\d+$"))
    expect(contract.flash.success).to_have_text("Contract C-00001 created")
    expect(contract.status).to_have_text("Active")
    expect(contract.monthly).to_have_text("€559.17")
    expect(contract.term).to_have_text("36 months")

    # the quote now links to its contract and can't be converted again
    contract.quote_link.click()
    quote = QuoteDetailPage(admin_page)
    expect(quote.status).to_have_text("Converted")
    expect(quote.convert_button).to_have_count(0)
    quote.view_contract_link.click()
    expect(ContractDetailPage(admin_page).number).to_have_text("C-00001")


def test_dashboard_counts_follow_quotes_and_contracts(
    admin_page: Page,
    active_contract: dict[str, Any],
    api: ApiClient,
    acme: dict[str, Any],
    golf: dict[str, Any],
) -> None:
    api.create_quote(acme["id"], golf["id"])

    dashboard = DashboardPage(admin_page).open()

    expect(dashboard.customers_count).to_have_text(str(Seed.CUSTOMER_COUNT))
    expect(dashboard.vehicles_count).to_have_text(str(Seed.VEHICLE_COUNT))
    expect(dashboard.open_quotes_count).to_have_text("1")
    expect(dashboard.active_contracts_count).to_have_text("1")

    dashboard.open_quotes_tile.click()
    expect(QuotesPage(admin_page).status_filter).to_have_value("Open")
