from pathlib import Path
from typing import Any

from playwright.sync_api import Dialog, Download, Locator, Page

from pages.base_page import BasePage, exact


class VehiclesPage(BasePage):
    """Vehicle list: fuel filter, row actions, CSV export / import links."""

    path = "/vehicles"

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.new_button = page.get_by_test_id("new-vehicle-button")
        self.export_button = page.get_by_test_id("export-csv-button")
        self.import_button = page.get_by_test_id("import-csv-button")
        self.fuel_filter = page.get_by_test_id("fuel-filter")
        self.table = page.get_by_test_id("vehicles-table")
        self.rows = page.get_by_test_id("vehicle-row")
        self.count = page.get_by_test_id("vehicles-count")
        self.empty_message = page.get_by_test_id("vehicles-empty")

    def filter_by_fuel(self, fuel_type: str) -> "VehiclesPage":
        """Select a fuel type ("" = All). The filter submits itself on change."""
        with self.page.expect_navigation():
            self.fuel_filter.select_option(fuel_type)
        return self

    def row(self, model: str) -> Locator:
        return self.rows.filter(
            has=self.page.get_by_test_id("vehicle-model").filter(has_text=exact(model))
        )

    def click_new(self) -> "VehicleFormPage":
        self.new_button.click()
        return VehicleFormPage(self.page)

    def edit(self, model: str) -> "VehicleFormPage":
        self.row(model).get_by_test_id("edit-vehicle-button").click()
        return VehicleFormPage(self.page)

    def delete(self, model: str, confirm: bool = True) -> str:
        messages: list[str] = []

        def answer(dialog: Dialog) -> None:
            messages.append(dialog.message)
            if confirm:
                dialog.accept()
            else:
                dialog.dismiss()

        self.page.once("dialog", answer)
        self.row(model).get_by_test_id("delete-vehicle-button").click()
        return messages[0] if messages else ""

    def export_csv(self) -> Download:
        """Click Export CSV; returns the Download (save_as, path, suggested_filename)."""
        with self.page.expect_download() as download_info:
            self.export_button.click()
        return download_info.value

    def open_import(self) -> "VehicleImportPage":
        self.import_button.click()
        return VehicleImportPage(self.page)


class VehicleFormPage(BasePage):
    path = "/vehicles/new"

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.form = page.get_by_test_id("vehicle-form")
        self.make_input = page.get_by_test_id("make-input")
        self.model_input = page.get_by_test_id("model-input")
        self.year_input = page.get_by_test_id("year-input")
        self.fuel_select = page.get_by_test_id("fuel-type-select")
        self.price_input = page.get_by_test_id("price-input")
        self.save_button = page.get_by_test_id("save-button")
        self.cancel_link = page.get_by_test_id("cancel-link")

    def fill(
        self,
        make: str | None = None,
        model: str | None = None,
        year: int | str | None = None,
        fuel_type: str | None = None,
        price: str | None = None,
    ) -> "VehicleFormPage":
        for locator, value in (
            (self.make_input, make),
            (self.model_input, model),
            (self.year_input, year),
            (self.price_input, price),
        ):
            if value is not None:
                locator.fill(str(value))
        if fuel_type is not None:
            self.fuel_select.select_option(fuel_type)
        return self

    def fill_from(self, data: dict[str, Any]) -> "VehicleFormPage":
        keys = ("make", "model", "year", "fuel_type", "price")
        return self.fill(**{k: data.get(k) for k in keys})

    def save(self) -> VehiclesPage:
        self.save_button.click()
        return VehiclesPage(self.page)


class VehicleImportPage(BasePage):
    path = "/vehicles/import"

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.file_input = page.get_by_test_id("file-input")
        self.upload_button = page.get_by_test_id("upload-button")
        self.result = page.get_by_test_id("import-result")
        self.imported_count = page.get_by_test_id("imported-count")
        self.error_count = page.get_by_test_id("import-error-count")
        self.row_errors = page.get_by_test_id("import-error")
        self.back_link = page.get_by_test_id("back-link")

    def upload(self, file: Path | None) -> "VehicleImportPage":
        """Choose a file (None = submit without a file) and upload it."""
        if file is not None:
            self.file_input.set_input_files(file)
        self.upload_button.click()
        return self

    def upload_content(self, name: str, content: str) -> "VehicleImportPage":
        """Upload an in-memory file - no temp file needed."""
        self.file_input.set_input_files(
            files=[{"name": name, "mimeType": "text/csv", "buffer": content.encode("utf-8")}]
        )
        self.upload_button.click()
        return self
