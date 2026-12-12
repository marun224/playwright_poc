"""Quote preview (data-driven), quote -> contract lifecycle and its status codes."""

from datetime import date
from typing import Any

import pytest

from api.client import ApiClient
from data.lease_cases import LEASE_CASES, LeaseCase

pytestmark = pytest.mark.api


@pytest.mark.parametrize("case", LEASE_CASES, ids=lambda c: c.id)
def test_preview_matches_hand_calculation(api: ApiClient, case: LeaseCase) -> None:
    response = api.preview(case.price, case.term_months, case.km_per_year)

    assert response.ok
    assert response.json() == {
        "price": case.price,
        "term_months": case.term_months,
        "km_per_year": case.km_per_year,
        "rv_percent": case.rv_percent,
        "residual_value": case.residual,
        "depreciation": case.depreciation,
        "interest": case.interest,
        "service": case.service,
        "monthly_rental": case.monthly,
    }


@pytest.mark.parametrize(
    ("price", "term", "km", "message"),
    [
        ("0", 36, 20000, "Price must be greater than 0"),
        ("30000", 12, 20000, "Term must be one of 24, 36, 48, 60 months"),
        ("30000", 36, 4999, "Km per year must be between 5,000 and 60,000"),
        ("30000", 36, 60001, "Km per year must be between 5,000 and 60,000"),
        ("abc", 36, 20000, "price, term_months and km_per_year must be numbers"),
    ],
)
def test_preview_rejects_bad_input(
    api: ApiClient, price: str, term: int, km: int, message: str
) -> None:
    response = api.preview(price, term, km)

    assert response.status == 422
    assert response.json()["errors"] == {"input": message}


@pytest.mark.parametrize("km", [5000, 60000], ids=["min-km", "max-km"])
def test_preview_accepts_km_limits(api: ApiClient, km: int) -> None:
    assert api.preview("30000", 36, km).ok


def test_quote_contract_lifecycle(
    api: ApiClient, acme: dict[str, Any], golf: dict[str, Any]
) -> None:
    quote = api.create_quote(acme["id"], golf["id"], term_months=48, km_per_year=30000)
    assert quote["status"] == "Open"
    assert quote["monthly_rental"] == "546.25"  # RV 34% -> 10,200; 412.50 + 83.75 + 50.00

    detail = api.request.get(f"/api/quotes/{quote['id']}").json()
    assert detail["breakdown"]["rv_percent"] == "34"

    contract = api.convert_quote(quote["id"])
    assert contract["quote_id"] == quote["id"]
    assert contract["status"] == "Active"
    assert contract["start_date"] == date.today().isoformat()
    assert contract["monthly_rental"] == quote["monthly_rental"]

    again = api.request.post(f"/api/quotes/{quote['id']}/convert")
    assert again.status == 409
    assert again.json() == {"detail": "Only open quotes can be converted"}

    ended = api.terminate_contract(contract["id"], "Sold")
    assert ended["status"] == "Terminated"
    assert ended["terminated_on"] == date.today().isoformat()

    twice = api.request.post(f"/api/contracts/{contract['id']}/terminate", data={"reason": "x"})
    assert twice.status == 409
    assert twice.json() == {"detail": "Contract is already terminated"}

    assert api.dashboard() == {
        "customers": 12, "vehicles": 6, "open_quotes": 0, "active_contracts": 0,
    }  # fmt: skip


def test_terminate_requires_reason(api: ApiClient, active_contract: dict[str, Any]) -> None:
    response = api.request.post(
        f"/api/contracts/{active_contract['id']}/terminate", data={"reason": "   "}
    )

    assert response.status == 422
    assert response.json()["errors"] == {"reason": "Enter a termination reason"}


def test_quote_needs_existing_customer_and_vehicle(api: ApiClient) -> None:
    response = api.request.post(
        "/api/quotes",
        data={"customer_id": 9999, "vehicle_id": 9999, "term_months": 36, "km_per_year": 20000},
    )

    assert response.status == 422
    assert response.json()["errors"] == {
        "customer_id": "Select a customer",
        "vehicle_id": "Select a vehicle",
    }


def test_contract_end_date_is_term_months_after_start(
    api: ApiClient, acme: dict[str, Any], golf: dict[str, Any]
) -> None:
    quote = api.create_quote(acme["id"], golf["id"], term_months=24)

    contract = api.convert_quote(quote["id"])

    start, end = (
        date.fromisoformat(contract["start_date"]),
        date.fromisoformat(contract["end_date"]),
    )
    assert (end.year - start.year) * 12 + (end.month - start.month) == 24
