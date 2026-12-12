from typing import TYPE_CHECKING

from playwright.sync_api import Locator, Page

from pages.base_page import BasePage, exact

if TYPE_CHECKING:
    from pages.contracts_page import ContractDetailPage


class QuotesPage(BasePage):
    """Quote list with status filter."""

    path = "/quotes"

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.new_button = page.get_by_test_id("new-quote-button")
        self.status_filter = page.get_by_test_id("status-filter")
        self.table = page.get_by_test_id("quotes-table")
        self.rows = page.get_by_test_id("quote-row")
        self.empty_message = page.get_by_test_id("quotes-empty")

    def filter_by_status(self, status: str) -> "QuotesPage":
        with self.page.expect_navigation():
            self.status_filter.select_option(status)
        return self

    def row(self, number: str) -> Locator:
        return self.rows.filter(
            has=self.page.get_by_test_id("quote-number").filter(has_text=exact(number))
        )

    def open_quote(self, number: str) -> "QuoteDetailPage":
        self.row(number).get_by_test_id("quote-number").click()
        return QuoteDetailPage(self.page)

    def click_new(self) -> "NewQuotePage":
        self.new_button.click()
        return NewQuotePage(self.page)


class NewQuotePage(BasePage):
    """Quote form with the live monthly-rental preview panel."""

    path = "/quotes/new"

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.form = page.get_by_test_id("quote-form")
        self.customer_select = page.get_by_test_id("customer-select")
        self.vehicle_select = page.get_by_test_id("vehicle-select")
        self.term_select = page.get_by_test_id("term-select")
        self.km_input = page.get_by_test_id("km-input")
        self.save_button = page.get_by_test_id("save-quote-button")
        # preview panel
        self.preview_panel = page.get_by_test_id("preview-panel")
        self.preview_placeholder = page.get_by_test_id("preview-placeholder")
        self.preview_loading = page.get_by_test_id("preview-loading")
        self.preview_error = page.get_by_test_id("preview-error")
        self.preview_result = page.get_by_test_id("preview-result")
        self.preview_rv = page.get_by_test_id("preview-rv")
        self.preview_residual = page.get_by_test_id("preview-residual")
        self.preview_depreciation = page.get_by_test_id("preview-depreciation")
        self.preview_interest = page.get_by_test_id("preview-interest")
        self.preview_service = page.get_by_test_id("preview-service")
        self.preview_monthly = page.get_by_test_id("preview-monthly")

    def open_for_customer(self, customer_id: int) -> "NewQuotePage":
        self.page.goto(f"{self.path}?customer_id={customer_id}")
        return self

    def choose_customer(self, name: str) -> "NewQuotePage":
        self.customer_select.select_option(label=name)
        return self

    def choose_vehicle(self, label_start: str) -> "NewQuotePage":
        """Pick a vehicle by the start of its option text, e.g. "Volkswagen Golf (2026)"."""
        option = self.vehicle_select.locator("option").filter(has_text=label_start).first
        value = option.get_attribute("value")
        self.vehicle_select.select_option(value)
        return self

    def choose_term(self, months: int) -> "NewQuotePage":
        self.term_select.select_option(str(months))
        return self

    def set_km(self, km_per_year: int | str) -> "NewQuotePage":
        self.km_input.fill(str(km_per_year))
        return self

    def fill(
        self,
        customer: str | None = None,
        vehicle: str | None = None,
        term_months: int | None = None,
        km_per_year: int | str | None = None,
    ) -> "NewQuotePage":
        if customer is not None:
            self.choose_customer(customer)
        if vehicle is not None:
            self.choose_vehicle(vehicle)
        if term_months is not None:
            self.choose_term(term_months)
        if km_per_year is not None:
            self.set_km(km_per_year)
        return self

    def save(self) -> "QuoteDetailPage":
        self.save_button.click()
        return QuoteDetailPage(self.page)


class QuoteDetailPage(BasePage):
    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.number = page.get_by_test_id("quote-number")
        self.status = page.get_by_test_id("status-badge")
        self.customer = page.get_by_test_id("quote-customer")
        self.vehicle = page.get_by_test_id("quote-vehicle")
        self.price = page.get_by_test_id("quote-price")
        self.term = page.get_by_test_id("quote-term")
        self.km = page.get_by_test_id("quote-km")
        self.residual = page.get_by_test_id("quote-residual")
        self.depreciation = page.get_by_test_id("quote-depreciation")
        self.interest = page.get_by_test_id("quote-interest")
        self.service = page.get_by_test_id("quote-service")
        self.monthly = page.get_by_test_id("quote-monthly")
        self.convert_button = page.get_by_test_id("convert-button")
        self.view_contract_link = page.get_by_test_id("view-contract-link")
        self.back_link = page.get_by_test_id("back-link")

    def open_id(self, quote_id: int) -> "QuoteDetailPage":
        self.page.goto(f"/quotes/{quote_id}")
        return self

    def convert(self) -> "ContractDetailPage":
        from pages.contracts_page import ContractDetailPage  # local import avoids a cycle

        self.convert_button.click()
        return ContractDetailPage(self.page)
