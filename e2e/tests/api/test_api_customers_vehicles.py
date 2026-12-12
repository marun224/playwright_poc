"""Customer and vehicle endpoints: CRUD, pagination, validation (422) and conflicts (409)."""

from typing import Any

import pytest

from api.client import ApiClient
from config import Seed
from data.factories import customer_data, vehicle_data

pytestmark = pytest.mark.api


# ---------------------------------------------------------------- customers


def test_customer_crud(api: ApiClient) -> None:
    data = customer_data()

    created = api.create_customer(data)
    assert {k: created[k] for k in data} == data
    assert api.get_customer(created["id"]) == created

    response = api.request.put(f"/api/customers/{created['id']}", data={**data, "city": "Leuven"})
    assert response.status == 200
    assert response.json()["city"] == "Leuven"

    api.delete_customer(created["id"])
    assert api.request.get(f"/api/customers/{created['id']}").status == 404


@pytest.mark.parametrize(
    ("page", "size", "count", "pages"),
    [(1, 10, 10, 2), (2, 10, 2, 2), (1, 5, 5, 3), (3, 5, 2, 3), (1, 100, 12, 1), (9, 10, 0, 2)],
)
def test_customer_pagination(api: ApiClient, page: int, size: int, count: int, pages: int) -> None:
    body = api.list_customers(page=page, size=size)

    assert len(body["items"]) == count
    assert body["total"] == Seed.CUSTOMER_COUNT
    assert body["pages"] == pages
    assert body["page"] == page


def test_customer_validation_returns_all_errors(api: ApiClient) -> None:
    response = api.request.post("/api/customers", data={"phone": "abc"})

    assert response.status == 422
    assert response.json() == {
        "detail": "Validation failed",
        "errors": {
            "name": "Name is required",
            "email": "Email is required",
            "phone": "Phone may contain only digits, spaces and + - ( )",
        },
    }


def test_customer_not_found(api: ApiClient) -> None:
    response = api.request.get("/api/customers/99999")

    assert response.status == 404
    assert response.json() == {"detail": "Customer 99999 not found"}


def test_delete_customer_with_quote_conflicts(api: ApiClient, open_quote: dict[str, Any]) -> None:
    response = api.request.delete(f"/api/customers/{open_quote['customer_id']}")

    assert response.status == 409
    assert response.json() == {"detail": "Customer has quotes and cannot be deleted"}


# ---------------------------------------------------------------- vehicles


def test_vehicle_crud_and_filter(api: ApiClient) -> None:
    data = vehicle_data(fuel_type="Hybrid", price="31999.99")

    created = api.create_vehicle(data)
    assert created["price"] == "31999.99"

    hybrids = [v["model"] for v in api.list_vehicles(fuel_type="Hybrid")]
    assert hybrids.count(data["model"]) == 1
    assert "Corolla" in hybrids

    assert api.request.delete(f"/api/vehicles/{created['id']}").status == 204
    assert len(api.list_vehicles()) == Seed.VEHICLE_COUNT


@pytest.mark.parametrize(
    ("price", "stored"), [("25000", "25000.00"), ("25000.5", "25000.50"), (25000.25, "25000.25")]
)
def test_vehicle_price_is_normalised(api: ApiClient, price: Any, stored: str) -> None:
    assert api.create_vehicle(vehicle_data(price=price))["price"] == stored


def test_delete_vehicle_with_quote_conflicts(api: ApiClient, open_quote: dict[str, Any]) -> None:
    response = api.request.delete(f"/api/vehicles/{open_quote['vehicle_id']}")

    assert response.status == 409
    assert response.json() == {"detail": "Vehicle is used in quotes and cannot be deleted"}


@pytest.mark.empty_db
def test_empty_db_marker_gives_empty_lists(api: ApiClient) -> None:
    assert api.list_customers()["total"] == 0
    assert api.list_vehicles() == []
