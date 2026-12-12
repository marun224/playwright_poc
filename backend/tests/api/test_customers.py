import pytest
from fastapi.testclient import TestClient


def test_list_is_paginated(admin: TestClient) -> None:
    page1 = admin.get("/api/customers").json()
    page2 = admin.get("/api/customers", params={"page": 2}).json()

    assert page1["total"] == 12
    assert page1["pages"] == 2
    assert len(page1["items"]) == 10
    assert len(page2["items"]) == 2
    assert page1["items"][0]["name"] == "Acme Logistics"  # sorted by name


def test_search_matches_name_email_and_city(admin: TestClient) -> None:
    def names(q: str) -> list[str]:
        return [c["name"] for c in admin.get("/api/customers", params={"q": q}).json()["items"]]

    assert names("harbor") == ["Blue Harbor Foods"]
    assert names("iris-soft") == ["Iris Software"]
    assert names("ghent") == ["Cedar Consulting"]
    assert names("zzz") == []


def test_create_update_delete(admin: TestClient) -> None:
    created = admin.post(
        "/api/customers",
        json={"name": "Nova Labs", "email": "Fleet@Nova.example", "city": "Ghent"},
    )
    assert created.status_code == 201
    customer = created.json()
    assert customer["email"] == "fleet@nova.example"  # normalised to lower case

    updated = admin.put(
        f"/api/customers/{customer['id']}",
        json={"name": "Nova Labs NV", "email": "fleet@nova.example", "phone": "+32 9 123"},
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Nova Labs NV"

    assert admin.delete(f"/api/customers/{customer['id']}").status_code == 204
    assert admin.get(f"/api/customers/{customer['id']}").status_code == 404


@pytest.mark.parametrize(
    ("payload", "field", "message"),
    [
        ({"email": "a@b.example"}, "name", "Name is required"),
        ({"name": "A", "email": "a@b.example"}, "name", "Name must be 2-100 characters"),
        ({"name": "Ab"}, "email", "Email is required"),
        ({"name": "Ab", "email": "not-an-email"}, "email", "Enter a valid email address"),
        (
            {"name": "Ab", "email": "fleet@acme-logistics.example"},
            "email",
            "A customer with this email already exists",
        ),
        (
            {"name": "Ab", "email": "a@b.example", "phone": "abc"},
            "phone",
            "Phone may contain only digits, spaces and + - ( )",
        ),
    ],
)
def test_validation_errors(admin: TestClient, payload: dict, field: str, message: str) -> None:  # type: ignore[type-arg]
    response = admin.post("/api/customers", json=payload)

    assert response.status_code == 422
    assert response.json()["errors"][field] == message


def test_cannot_delete_customer_with_quotes(admin: TestClient, acme_id: int, golf_id: int) -> None:
    admin.post(
        "/api/quotes",
        json={
            "customer_id": acme_id,
            "vehicle_id": golf_id,
            "term_months": 36,
            "km_per_year": 20000,
        },
    )

    response = admin.delete(f"/api/customers/{acme_id}")

    assert response.status_code == 409
    assert response.json()["detail"] == "Customer has quotes and cannot be deleted"


def test_create_customer_via_page_form(admin: TestClient) -> None:
    response = admin.post(
        "/customers/new",
        data={"name": "Form Co", "email": "form@co.example"},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert 'data-testid="flash-success"' in response.text
    assert "Customer Form Co created" in response.text


def test_page_form_shows_errors_and_keeps_values(admin: TestClient) -> None:
    response = admin.post("/customers/new", data={"name": "Kept Name", "email": "bad"})

    assert response.status_code == 422
    assert 'data-testid="email-error"' in response.text
    assert 'value="Kept Name"' in response.text
