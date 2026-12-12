from datetime import date
from typing import Any

from fastapi.testclient import TestClient

from app.services import add_months


def _quote(admin: TestClient, customer_id: int, vehicle_id: int, **extra: Any) -> dict[str, Any]:
    payload = {
        "customer_id": customer_id,
        "vehicle_id": vehicle_id,
        "term_months": 36,
        "km_per_year": 20000,
        **extra,
    }
    response = admin.post("/api/quotes", json=payload)
    assert response.status_code == 201, response.text
    return dict(response.json())


def test_preview_matches_plan_example(viewer: TestClient) -> None:
    response = viewer.post(
        "/api/quotes/preview", json={"price": "30000", "term_months": 36, "km_per_year": 20000}
    )

    assert response.status_code == 200
    assert response.json() == {
        "price": "30000.00",
        "term_months": 36,
        "km_per_year": 20000,
        "rv_percent": "48",
        "residual_value": "14400.00",
        "depreciation": "433.33",
        "interest": "92.50",
        "service": "33.33",
        "monthly_rental": "559.17",
    }


def test_preview_rejects_invalid_km(admin: TestClient) -> None:
    response = admin.post(
        "/api/quotes/preview", json={"price": "30000", "term_months": 36, "km_per_year": 100}
    )

    assert response.status_code == 422
    assert response.json()["errors"]["input"] == "Km per year must be between 5,000 and 60,000"


def test_create_quote_uses_vehicle_price(admin: TestClient, acme_id: int, golf_id: int) -> None:
    quote = _quote(admin, acme_id, golf_id)

    assert quote["number"] == "Q-00001"
    assert quote["price"] == "30000.00"
    assert quote["monthly_rental"] == "559.17"
    assert quote["status"] == "Open"


def test_quote_validation(admin: TestClient) -> None:
    response = admin.post("/api/quotes", json={"term_months": 12, "km_per_year": "x"})

    assert response.status_code == 422
    assert set(response.json()["errors"]) == {
        "customer_id",
        "vehicle_id",
        "term_months",
        "km_per_year",
    }


def test_convert_and_terminate(admin: TestClient, acme_id: int, golf_id: int) -> None:
    quote = _quote(admin, acme_id, golf_id)

    converted = admin.post(f"/api/quotes/{quote['id']}/convert")
    assert converted.status_code == 201
    contract = converted.json()
    assert contract["number"] == "C-00001"
    assert contract["status"] == "Active"
    assert contract["start_date"] == date.today().isoformat()
    assert contract["end_date"] == add_months(date.today(), 36).isoformat()
    assert admin.get(f"/api/quotes/{quote['id']}").json()["status"] == "Converted"

    again = admin.post(f"/api/quotes/{quote['id']}/convert")
    assert again.status_code == 409

    no_reason = admin.post(f"/api/contracts/{contract['id']}/terminate", json={})
    assert no_reason.status_code == 422
    assert no_reason.json()["errors"]["reason"] == "Enter a termination reason"

    terminated = admin.post(
        f"/api/contracts/{contract['id']}/terminate", json={"reason": "Vehicle sold"}
    )
    assert terminated.json()["status"] == "Terminated"
    assert terminated.json()["termination_reason"] == "Vehicle sold"

    twice = admin.post(f"/api/contracts/{contract['id']}/terminate", json={"reason": "x"})
    assert twice.status_code == 409


def test_dashboard_counts(admin: TestClient, acme_id: int, golf_id: int) -> None:
    q1 = _quote(admin, acme_id, golf_id)
    _quote(admin, acme_id, golf_id, term_months=48)
    admin.post(f"/api/quotes/{q1['id']}/convert")

    assert admin.get("/api/dashboard").json() == {
        "customers": 12,
        "vehicles": 6,
        "open_quotes": 1,
        "active_contracts": 1,
    }


def test_add_months_clamps_to_month_end() -> None:
    assert add_months(date(2026, 1, 31), 1) == date(2026, 2, 28)
    assert add_months(date(2026, 11, 15), 36) == date(2029, 11, 15)


def test_terminate_via_page_without_reason_reopens_dialog(
    admin: TestClient, acme_id: int, golf_id: int
) -> None:
    quote = _quote(admin, acme_id, golf_id)
    contract = admin.post(f"/api/quotes/{quote['id']}/convert").json()

    response = admin.post(f"/contracts/{contract['id']}/terminate", data={"reason": ""})

    assert response.status_code == 422
    assert "data-open-on-load" in response.text
    assert 'data-testid="reason-error"' in response.text
