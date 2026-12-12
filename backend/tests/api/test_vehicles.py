from datetime import date

import pytest
from fastapi.testclient import TestClient

VALID = {"make": "Kia", "model": "Niro", "year": 2026, "fuel_type": "Electric", "price": "39990"}


def test_list_and_filter(admin: TestClient) -> None:
    assert len(admin.get("/api/vehicles").json()) == 6
    diesel = admin.get("/api/vehicles", params={"fuel_type": "Diesel"}).json()
    assert {v["model"] for v in diesel} == {"320d", "Octavia"}


def test_create_update_delete(admin: TestClient) -> None:
    created = admin.post("/api/vehicles", json=VALID)
    assert created.status_code == 201
    vehicle = created.json()
    assert vehicle["price"] == "39990.00"

    updated = admin.put(f"/api/vehicles/{vehicle['id']}", json={**VALID, "price": "38500.50"})
    assert updated.json()["price"] == "38500.50"

    assert admin.delete(f"/api/vehicles/{vehicle['id']}").status_code == 204


@pytest.mark.parametrize(
    ("change", "field"),
    [
        ({"make": ""}, "make"),
        ({"model": ""}, "model"),
        ({"year": 1999}, "year"),
        ({"year": date.today().year + 2}, "year"),
        ({"year": "abc"}, "year"),
        ({"fuel_type": "Steam"}, "fuel_type"),
        ({"price": "0"}, "price"),
        ({"price": "-5"}, "price"),
        ({"price": "abc"}, "price"),
        ({"price": "100.123"}, "price"),
    ],
)
def test_validation_errors(admin: TestClient, change: dict, field: str) -> None:  # type: ignore[type-arg]
    response = admin.post("/api/vehicles", json={**VALID, **change})

    assert response.status_code == 422
    assert field in response.json()["errors"]


def test_export_csv(admin: TestClient) -> None:
    response = admin.get("/vehicles/export.csv")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert 'filename="vehicles.csv"' in response.headers["content-disposition"]
    lines = response.text.strip().split("\n")
    assert lines[0] == "make,model,year,fuel_type,price"
    assert "Volkswagen,Golf,2026,Petrol,30000.00" in lines
    assert len(lines) == 7


def test_import_csv_reports_bad_rows(admin: TestClient) -> None:
    content = (
        "make,model,year,fuel_type,price\n"
        "Kia,Niro,2026,Electric,39990\n"
        "Opel,,2026,Petrol,25000\n"
        "Ford,Puma,2026,Hybrid,28500.00\n"
    )
    response = admin.post(
        "/vehicles/import", files={"file": ("vehicles.csv", content.encode(), "text/csv")}
    )

    assert response.status_code == 200
    assert "2 vehicles imported" in response.text
    assert "Row 3: Model is required" in response.text
    assert len(admin.get("/api/vehicles").json()) == 8


def test_import_csv_wrong_header(admin: TestClient) -> None:
    response = admin.post(
        "/vehicles/import", files={"file": ("x.csv", b"brand,price\nKia,1\n", "text/csv")}
    )

    assert response.status_code == 422
    assert "CSV header must be: make,model,year,fuel_type,price" in response.text


def test_import_without_file(admin: TestClient) -> None:
    response = admin.post("/vehicles/import", data={})

    assert response.status_code == 422
    assert "Choose a CSV file to upload" in response.text
