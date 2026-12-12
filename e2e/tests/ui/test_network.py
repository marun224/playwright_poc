"""Network techniques on the quote preview (POST /api/quotes/preview):
waiting for a response, inspecting requests, mocking with page.route, aborting requests."""

import json

import pytest
from playwright.sync_api import Page, Request, Route, expect

from pages.quotes_page import NewQuotePage

pytestmark = pytest.mark.regression

PREVIEW_URL = "**/api/quotes/preview"


def _is_preview(request: Request) -> bool:
    return request.url.endswith("/api/quotes/preview") and request.method == "POST"


def test_wait_for_preview_response(admin_page: Page) -> None:
    quote = NewQuotePage(admin_page).open()

    with admin_page.expect_response(lambda r: _is_preview(r.request)) as response_info:
        quote.choose_vehicle("Volkswagen Golf")

    response = response_info.value
    assert response.status == 200
    assert response.request.post_data_json == {
        "price": "30000.00",
        "term_months": "36",
        "km_per_year": "20000",
    }
    assert response.json()["monthly_rental"] == "559.17"
    expect(quote.preview_monthly).to_have_text("€559.17")


def test_typing_is_debounced_to_one_request(admin_page: Page) -> None:
    quote = NewQuotePage(admin_page).open().fill(vehicle="Volkswagen Golf")
    expect(quote.preview_monthly).to_have_text("€559.17")
    sent: list[Request] = []
    admin_page.on("request", lambda r: sent.append(r) if _is_preview(r) else None)

    with admin_page.expect_response(lambda r: _is_preview(r.request)):
        quote.km_input.fill("")
        quote.km_input.press_sequentially("25000", delay=50)  # 5 key strokes < 300 ms debounce

    expect(quote.preview_rv).to_have_text("46")
    assert len(sent) == 1
    assert json.loads(sent[0].post_data or "{}")["km_per_year"] == "25000"


def test_mocked_preview_response(admin_page: Page) -> None:
    """Fake the backend answer: the UI must show whatever the API returns."""
    fake = {
        "price": "1.00", "term_months": 36, "km_per_year": 20000, "rv_percent": "99",
        "residual_value": "1.00", "depreciation": "1.00", "interest": "2.00",
        "service": "3.00", "monthly_rental": "1234567.89",
    }  # fmt: skip
    admin_page.route(PREVIEW_URL, lambda route: route.fulfill(json=fake))
    quote = NewQuotePage(admin_page).open()

    quote.choose_vehicle("Volkswagen Golf")

    expect(quote.preview_monthly).to_have_text("€1,234,567.89")
    expect(quote.preview_rv).to_have_text("99")


def test_server_error_shows_message(admin_page: Page) -> None:
    admin_page.route(
        PREVIEW_URL,
        lambda route: route.fulfill(status=500, json={"detail": "Calculation service unavailable"}),
    )
    quote = NewQuotePage(admin_page).open()

    quote.choose_vehicle("Volkswagen Golf")

    expect(quote.preview_error).to_have_text("Calculation service unavailable")
    expect(quote.preview_result).to_be_hidden()


def test_network_failure_shows_generic_message(admin_page: Page) -> None:
    admin_page.route(PREVIEW_URL, lambda route: route.abort("connectionrefused"))
    quote = NewQuotePage(admin_page).open()

    quote.choose_vehicle("Volkswagen Golf")

    expect(quote.preview_error).to_have_text("Could not calculate the rental")


def test_modify_request_before_it_reaches_the_server(admin_page: Page) -> None:
    """route.continue_ with changed post data: force 60 months whatever the form says."""

    def force_60_months(route: Route) -> None:
        body = route.request.post_data_json
        body["term_months"] = 60
        route.continue_(post_data=json.dumps(body))

    admin_page.route(PREVIEW_URL, force_60_months)
    quote = NewQuotePage(admin_page).open()

    quote.fill(vehicle="Volkswagen Golf", term_months=24)

    expect(quote.term_select).to_have_value("24")
    expect(quote.preview_rv).to_have_text("28")  # 60 months: 30% - 2% (20,000 km)


def test_save_is_still_server_validated_when_preview_is_mocked(admin_page: Page) -> None:
    """The preview is only a hint; the saved quote is always recalculated by the server."""
    admin_page.route(PREVIEW_URL, lambda route: route.fulfill(json={"monthly_rental": "1.00"}))
    quote = NewQuotePage(admin_page).open()

    quote.fill(customer="Acme Logistics", vehicle="Volkswagen Golf")
    detail = quote.save()

    expect(detail.monthly).to_have_text("€559.17")
