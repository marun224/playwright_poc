"""Vehicles: CRUD, fuel filter, CSV export (download) and CSV import (upload)."""

import csv
import io
import re
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from playwright.sync_api import Page, expect

from api.client import ApiClient
from config import DATA_DIR, Seed
from data.factories import vehicle_data
from data.lease_cases import euro
from pages.vehicles_page import VehicleFormPage, VehicleImportPage, VehiclesPage

pytestmark = pytest.mark.regression

CSV_DIR = DATA_DIR / "csv"
MAX_YEAR = date.today().year + 1


# ---------------------------------------------------------------- list, filter, CRUD


def test_list_shows_seeded_vehicles(admin_page: Page) -> None:
    vehicles = VehiclesPage(admin_page).open()

    expect(vehicles.rows).to_have_count(Seed.VEHICLE_COUNT)
    expect(vehicles.count).to_have_text("6 vehicles")
    golf = vehicles.row("Golf")
    expect(golf.get_by_test_id("vehicle-make")).to_have_text("Volkswagen")
    expect(golf.get_by_test_id("vehicle-price")).to_have_text("€30,000.00")


@pytest.mark.parametrize(
    ("fuel", "models"),
    [
        ("Diesel", ["320d", "Octavia"]),
        ("Electric", ["Model 3"]),
        ("Hybrid", ["Corolla"]),
        ("Petrol", ["Clio", "Golf"]),
    ],
)
def test_fuel_filter(admin_page: Page, fuel: str, models: list[str]) -> None:
    vehicles = VehiclesPage(admin_page).open().filter_by_fuel(fuel)

    expect(admin_page).to_have_url(re.compile(rf"/vehicles\?fuel_type={fuel}$"))
    expect(vehicles.rows.get_by_test_id("vehicle-fuel")).to_have_text([fuel] * len(models))
    expect(vehicles.rows.get_by_test_id("vehicle-model")).to_have_text(models)
    expect(vehicles.fuel_filter).to_have_value(fuel)


def test_fuel_filter_back_to_all(admin_page: Page) -> None:
    vehicles = VehiclesPage(admin_page).open().filter_by_fuel("Electric")
    expect(vehicles.rows).to_have_count(1)

    vehicles.filter_by_fuel("")

    expect(vehicles.rows).to_have_count(Seed.VEHICLE_COUNT)


def test_create_vehicle(admin_page: Page, api: ApiClient) -> None:
    data = vehicle_data()

    vehicles = VehiclesPage(admin_page).open().click_new().fill_from(data).save()

    label = f"{data['make']} {data['model']} ({data['year']})"
    expect(vehicles.flash.success).to_have_text(f"Vehicle {label} created")
    row = vehicles.row(data["model"])
    expect(row.get_by_test_id("vehicle-price")).to_have_text(euro(data["price"]))
    expect(row.get_by_test_id("vehicle-fuel")).to_have_text(data["fuel_type"])
    assert api.vehicle_by_model(data["model"])["price"] == data["price"]


def test_empty_vehicle_form_shows_all_errors(admin_page: Page) -> None:
    form = VehiclesPage(admin_page).open().click_new()

    form.save()

    form = VehicleFormPage(admin_page)
    expect(form.field_error("make")).to_have_text("Make is required")
    expect(form.field_error("model")).to_have_text("Model is required")
    expect(form.field_error("year")).to_have_text(f"Year must be between 2000 and {MAX_YEAR}")
    expect(form.field_error("fuel_type")).to_have_text("Select a fuel type")
    expect(form.field_error("price")).to_have_text(
        "Price must be greater than 0 and at most 1,000,000"
    )


@pytest.mark.parametrize(
    ("override", "field", "message"),
    [
        ({"year": 1999}, "year", f"Year must be between 2000 and {MAX_YEAR}"),
        ({"year": MAX_YEAR + 1}, "year", f"Year must be between 2000 and {MAX_YEAR}"),
        ({"price": "-1"}, "price", "Price must be greater than 0 and at most 1,000,000"),
        ({"price": "1000000.01"}, "price", "Price must be greater than 0 and at most 1,000,000"),
        ({"price": "25000.555"}, "price", "Price can have at most 2 decimals"),
        ({"price": "twenty"}, "price", "Price must be greater than 0 and at most 1,000,000"),
    ],
    ids=["year-too-old", "year-too-new", "negative-price", "price-too-high", "3-decimals", "text"],
)
def test_vehicle_validation(
    admin_page: Page, override: dict[str, Any], field: str, message: str
) -> None:
    form = VehiclesPage(admin_page).open().click_new().fill_from(vehicle_data(**override))

    form.save()

    expect(VehicleFormPage(admin_page).field_error(field)).to_have_text(message)


def test_edit_vehicle_price(admin_page: Page, api: ApiClient) -> None:
    vehicles = VehiclesPage(admin_page).open()

    form = vehicles.edit("Clio")
    expect(form.price_input).to_have_value("21900.00")
    vehicles = form.fill(price="22450.50").save()

    expect(vehicles.flash.success).to_have_text("Vehicle Renault Clio (2026) updated")
    expect(vehicles.row("Clio").get_by_test_id("vehicle-price")).to_have_text("€22,450.50")


def test_delete_vehicle(admin_page: Page, api: ApiClient) -> None:
    vehicle = api.create_vehicle(vehicle_data())
    vehicles = VehiclesPage(admin_page).open()

    message = vehicles.delete(vehicle["model"])

    assert message.startswith(f"Delete vehicle {vehicle['make']} {vehicle['model']}")
    expect(vehicles.row(vehicle["model"])).to_have_count(0)
    expect(vehicles.rows).to_have_count(Seed.VEHICLE_COUNT)


def test_vehicle_in_quote_cannot_be_deleted(admin_page: Page, open_quote: dict[str, Any]) -> None:
    vehicles = VehiclesPage(admin_page).open()

    vehicles.delete("Golf")

    expect(vehicles.flash.error).to_have_text("Vehicle is used in quotes and cannot be deleted")
    expect(vehicles.row("Golf")).to_have_count(1)


# ---------------------------------------------------------------- CSV export (download)


def test_export_csv_download(admin_page: Page, tmp_path: Path) -> None:
    download = VehiclesPage(admin_page).open().export_csv()

    assert download.suggested_filename == "vehicles.csv"
    saved = tmp_path / download.suggested_filename
    download.save_as(saved)
    rows = list(csv.DictReader(io.StringIO(saved.read_text(encoding="utf-8"))))
    assert len(rows) == Seed.VEHICLE_COUNT
    assert {"make": "Volkswagen", "model": "Golf", "year": "2026", "fuel_type": "Petrol",
            "price": "30000.00"} in rows  # fmt: skip


@pytest.mark.viewer
def test_viewer_can_export_csv(viewer_page: Page) -> None:
    download = VehiclesPage(viewer_page).open().export_csv()

    assert download.failure() is None
    assert (
        Path(download.path())
        .read_text(encoding="utf-8")
        .startswith("make,model,year,fuel_type,price")
    )


# ---------------------------------------------------------------- CSV import (upload)


def test_import_valid_file(admin_page: Page) -> None:
    importer = VehiclesPage(admin_page).open().open_import()

    importer.upload(CSV_DIR / "vehicles_valid.csv")

    expect(importer.imported_count).to_have_text("3 vehicles imported")
    expect(importer.row_errors).to_have_count(0)
    importer.back_link.click()
    vehicles = VehiclesPage(admin_page)
    expect(vehicles.rows).to_have_count(Seed.VEHICLE_COUNT + 3)
    expect(vehicles.row("Corsa").get_by_test_id("vehicle-price")).to_have_text("€21,250.50")


def test_import_mixed_file_reports_bad_rows(admin_page: Page, api: ApiClient) -> None:
    importer = VehicleImportPage(admin_page).open()

    importer.upload(CSV_DIR / "vehicles_mixed.csv")

    expect(importer.imported_count).to_have_text("2 vehicles imported")
    expect(importer.error_count).to_have_text("3 rows skipped:")
    expect(importer.row_errors).to_have_text(
        [
            "Row 3: Model is required",
            f"Row 4: Year must be between 2000 and {MAX_YEAR}",
            "Row 5: Select a fuel type; Price must be greater than 0 and at most 1,000,000",
        ]
    )
    assert len(api.list_vehicles()) == Seed.VEHICLE_COUNT + 2


@pytest.mark.parametrize(
    ("file_name", "message"),
    [
        ("vehicles_bad_header.csv", "CSV header must be: make,model,year,fuel_type,price"),
        ("vehicles_header_only.csv", "The CSV file has no data rows"),
    ],
)
def test_import_rejects_file(
    admin_page: Page, api: ApiClient, file_name: str, message: str
) -> None:
    importer = VehicleImportPage(admin_page).open()

    importer.upload(CSV_DIR / file_name)

    expect(importer.field_error("file")).to_have_text(message)
    expect(importer.result).to_have_count(0)
    assert len(api.list_vehicles()) == Seed.VEHICLE_COUNT


def test_import_without_choosing_a_file(admin_page: Page) -> None:
    importer = VehicleImportPage(admin_page).open()

    importer.upload(None)

    expect(importer.field_error("file")).to_have_text("Choose a CSV file to upload")


def test_import_in_memory_file(admin_page: Page) -> None:
    """set_input_files with a buffer: no file on disk needed."""
    importer = VehicleImportPage(admin_page).open()

    importer.upload_content(
        "generated.csv", "make,model,year,fuel_type,price\nMini,Cooper,2026,Petrol,27900\n"
    )

    expect(importer.imported_count).to_have_text("1 vehicle imported")


def test_export_then_reimport_round_trip(admin_page: Page, api: ApiClient, tmp_path: Path) -> None:
    exported = tmp_path / "export.csv"
    VehiclesPage(admin_page).open().export_csv().save_as(exported)

    importer = VehicleImportPage(admin_page).open().upload(exported)

    expect(importer.imported_count).to_have_text(f"{Seed.VEHICLE_COUNT} vehicles imported")
    assert len(api.list_vehicles()) == 2 * Seed.VEHICLE_COUNT
