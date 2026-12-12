from playwright.sync_api import Locator, Page

from pages.base_page import BasePage, exact


class ContractsPage(BasePage):
    """Contract list with status filter."""

    path = "/contracts"

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.status_filter = page.get_by_test_id("status-filter")
        self.table = page.get_by_test_id("contracts-table")
        self.rows = page.get_by_test_id("contract-row")
        self.empty_message = page.get_by_test_id("contracts-empty")

    def filter_by_status(self, status: str) -> "ContractsPage":
        with self.page.expect_navigation():
            self.status_filter.select_option(status)
        return self

    def row(self, number: str) -> Locator:
        return self.rows.filter(
            has=self.page.get_by_test_id("contract-number").filter(has_text=exact(number))
        )

    def open_contract(self, number: str) -> "ContractDetailPage":
        self.row(number).get_by_test_id("contract-number").click()
        return ContractDetailPage(self.page)


class ContractDetailPage(BasePage):
    """Contract detail with the terminate <dialog>."""

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.number = page.get_by_test_id("contract-number")
        self.status = page.get_by_test_id("status-badge")
        self.customer = page.get_by_test_id("contract-customer")
        self.vehicle = page.get_by_test_id("contract-vehicle")
        self.quote_link = page.get_by_test_id("contract-quote-link")
        self.term = page.get_by_test_id("contract-term")
        self.km = page.get_by_test_id("contract-km")
        self.start_date = page.get_by_test_id("contract-start")
        self.end_date = page.get_by_test_id("contract-end")
        self.monthly = page.get_by_test_id("contract-monthly")
        self.terminated_on = page.get_by_test_id("contract-terminated-on")
        self.termination_reason = page.get_by_test_id("contract-termination-reason")
        self.terminate_button = page.get_by_test_id("terminate-button")
        # terminate dialog
        self.terminate_dialog = page.get_by_test_id("terminate-dialog")
        self.reason_input = page.get_by_test_id("reason-input")
        self.reason_error = page.get_by_test_id("reason-error")
        self.confirm_terminate_button = page.get_by_test_id("confirm-terminate-button")
        self.cancel_terminate_button = page.get_by_test_id("cancel-terminate-button")

    def open_id(self, contract_id: int) -> "ContractDetailPage":
        self.page.goto(f"/contracts/{contract_id}")
        return self

    def open_terminate_dialog(self) -> "ContractDetailPage":
        self.terminate_button.click()
        return self

    def terminate(self, reason: str) -> "ContractDetailPage":
        """Open the dialog, enter a reason and confirm."""
        self.open_terminate_dialog()
        self.reason_input.fill(reason)
        self.confirm_terminate_button.click()
        return self

    def cancel_terminate(self) -> "ContractDetailPage":
        self.cancel_terminate_button.click()
        return self
