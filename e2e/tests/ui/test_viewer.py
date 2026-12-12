"""Read-only viewer: can look at everything, cannot change anything (UI + forged requests)."""

from typing import Any

import pytest
from playwright.sync_api import Page, expect

from api.client import ApiClient
from pages.contracts_page import ContractDetailPage
from pages.quotes_page import QuoteDetailPage, QuotesPage

pytestmark = [pytest.mark.regression, pytest.mark.viewer]


def test_viewer_sees_quote_but_cannot_convert(
    viewer_page: Page, open_quote: dict[str, Any]
) -> None:
    detail = QuoteDetailPage(viewer_page).open_id(open_quote["id"])

    expect(detail.monthly).to_have_text("€559.17")
    expect(detail.convert_button).to_have_count(0)
    expect(QuotesPage(viewer_page).open().new_button).to_have_count(0)


def test_viewer_sees_contract_but_cannot_terminate(
    viewer_page: Page, active_contract: dict[str, Any]
) -> None:
    contract = ContractDetailPage(viewer_page).open_id(active_contract["id"])

    expect(contract.status).to_have_text("Active")
    expect(contract.terminate_button).to_have_count(0)
    expect(contract.terminate_dialog).to_have_count(0)


@pytest.mark.parametrize(
    ("path", "form"),
    [
        ("/customers/new", {"name": "Sneaky", "email": "sneaky@example.test"}),
        ("/customers/1/delete", {}),
        ("/vehicles/1/delete", {}),
        ("/quotes/1/convert", {}),
        ("/contracts/1/terminate", {"reason": "sneaky"}),
    ],
)
def test_forged_form_post_is_rejected(
    viewer_page: Page,
    api: ApiClient,
    active_contract: dict[str, Any],
    path: str,
    form: dict[str, str],
) -> None:
    """Even if a viewer posts a form directly (same cookies), the server says 403."""
    before = api.dashboard()

    response = viewer_page.request.post(path, form=form, max_redirects=0)

    assert response.status == 403
    assert api.dashboard() == before
    assert api.get_contract(active_contract["id"])["status"] == "Active"


def test_viewer_live_preview_still_works(viewer_page: Page) -> None:
    """The calculator page is admin-only, but the preview API is read-only and allowed."""
    response = viewer_page.request.post(
        "/api/quotes/preview", data={"price": "30000", "term_months": 36, "km_per_year": 20000}
    )

    assert response.ok
    assert response.json()["monthly_rental"] == "559.17"
