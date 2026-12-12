import pytest
from fastapi.testclient import TestClient


@pytest.mark.parametrize(
    ("path", "testid"),
    [
        ("/", "count-customers"),
        ("/customers", "customers-table"),
        ("/customers/new", "customer-form"),
        ("/vehicles", "vehicles-table"),
        ("/vehicles/new", "vehicle-form"),
        ("/vehicles/import", "import-form"),
        ("/quotes", "quotes-empty"),
        ("/quotes/new", "quote-form"),
        ("/contracts", "contracts-empty"),
        ("/health", "health-db"),
    ],
)
def test_admin_pages_render(admin: TestClient, path: str, testid: str) -> None:
    response = admin.get(path)

    assert response.status_code == 200
    assert f'data-testid="{testid}"' in response.text


def test_unknown_page_shows_404_page(admin: TestClient) -> None:
    response = admin.get("/no-such-page")

    assert response.status_code == 404
    assert 'data-testid="error-message"' in response.text


def test_missing_customer_shows_404_page(admin: TestClient) -> None:
    response = admin.get("/customers/9999/edit")

    assert response.status_code == 404
    assert "Customer 9999 not found" in response.text


def test_reset_empties_business_data_but_keeps_users(client: TestClient) -> None:
    response = client.post("/api/test/reset")

    assert response.status_code == 200
    assert response.json()["counts"] == {
        "customers": 0,
        "vehicles": 0,
        "open_quotes": 0,
        "active_contracts": 0,
    }
    login = client.post("/api/auth/login", json={"username": "viewer", "password": "viewer123"})
    assert login.status_code == 200


def test_seed_restores_sample_data(client: TestClient) -> None:
    client.post("/api/test/reset")

    counts = client.post("/api/test/seed").json()["counts"]

    assert counts["customers"] == 12
    assert counts["vehicles"] == 6
