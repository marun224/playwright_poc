from typing import Any
from urllib.parse import urlencode

from playwright.sync_api import Dialog, Locator, Page

from pages.base_page import BasePage, exact


class CustomersPage(BasePage):
    """Customer list: search, pagination, row actions."""

    path = "/customers"

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.new_button = page.get_by_test_id("new-customer-button")
        self.search_input = page.get_by_test_id("search-input")
        self.search_button = page.get_by_test_id("search-button")
        self.clear_search_link = page.get_by_test_id("clear-search-link")
        self.table = page.get_by_test_id("customers-table")
        self.rows = page.get_by_test_id("customer-row")
        self.names = page.get_by_test_id("customer-name")
        self.empty_message = page.get_by_test_id("customers-empty")
        self.pagination_info = page.get_by_test_id("pagination-info")
        self.next_button = page.get_by_test_id("pagination-next")
        self.prev_button = page.get_by_test_id("pagination-prev")

    def open_with(self, q: str = "", page_no: int = 1) -> "CustomersPage":
        self.page.goto(f"{self.path}?{urlencode({'q': q, 'page': page_no})}")
        return self

    def search(self, text: str) -> "CustomersPage":
        self.search_input.fill(text)
        self.search_button.click()
        return self

    def row(self, name: str) -> Locator:
        """The table row whose name cell is exactly `name`."""
        return self.rows.filter(
            has=self.page.get_by_test_id("customer-name").filter(has_text=exact(name))
        )

    def click_new(self) -> "CustomerFormPage":
        self.new_button.click()
        return CustomerFormPage(self.page)

    def edit(self, name: str) -> "CustomerFormPage":
        self.row(name).get_by_test_id("edit-customer-button").click()
        return CustomerFormPage(self.page)

    def delete(self, name: str, confirm: bool = True) -> str:
        """Click Delete on a row and answer the browser's confirm() dialog.

        Returns the dialog text so tests can check it.
        """
        messages: list[str] = []

        def answer(dialog: Dialog) -> None:
            messages.append(dialog.message)
            if confirm:
                dialog.accept()
            else:
                dialog.dismiss()

        self.page.once("dialog", answer)
        self.row(name).get_by_test_id("delete-customer-button").click()
        return messages[0] if messages else ""


class CustomerFormPage(BasePage):
    """New / edit customer form."""

    path = "/customers/new"

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.form = page.get_by_test_id("customer-form")
        self.name_input = page.get_by_test_id("name-input")
        self.email_input = page.get_by_test_id("email-input")
        self.phone_input = page.get_by_test_id("phone-input")
        self.city_input = page.get_by_test_id("city-input")
        self.save_button = page.get_by_test_id("save-button")
        self.cancel_link = page.get_by_test_id("cancel-link")

    def fill(
        self,
        name: str | None = None,
        email: str | None = None,
        phone: str | None = None,
        city: str | None = None,
    ) -> "CustomerFormPage":
        """Fill only the fields that are given ("" clears a field)."""
        for locator, value in (
            (self.name_input, name),
            (self.email_input, email),
            (self.phone_input, phone),
            (self.city_input, city),
        ):
            if value is not None:
                locator.fill(value)
        return self

    def fill_from(self, data: dict[str, Any]) -> "CustomerFormPage":
        return self.fill(**{k: data.get(k) for k in ("name", "email", "phone", "city")})

    def save(self) -> CustomersPage:
        """Submit. On success the app goes back to the list; on errors it stays on the form."""
        self.save_button.click()
        return CustomersPage(self.page)

    def cancel(self) -> CustomersPage:
        self.cancel_link.click()
        return CustomersPage(self.page)
