from playwright.sync_api import Page

from pages.base_page import BasePage


class DashboardPage(BasePage):
    path = "/"

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.customers_count = page.get_by_test_id("count-customers")
        self.vehicles_count = page.get_by_test_id("count-vehicles")
        self.open_quotes_count = page.get_by_test_id("count-open-quotes")
        self.active_contracts_count = page.get_by_test_id("count-active-contracts")
        self.customers_tile = page.get_by_test_id("tile-customers")
        self.vehicles_tile = page.get_by_test_id("tile-vehicles")
        self.open_quotes_tile = page.get_by_test_id("tile-open-quotes")
        self.active_contracts_tile = page.get_by_test_id("tile-active-contracts")
        self.new_quote_button = page.get_by_test_id("new-quote-button")
