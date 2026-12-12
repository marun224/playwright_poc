"""Full lease lifecycle through the UI only (no API shortcuts), as a business user would do it.

customer -> vehicle -> quote (live preview) -> contract -> terminate -> dashboard
"""

from datetime import date

import pytest
from playwright.sync_api import Page, expect

from data.factories import customer_data, vehicle_data
from data.lease_cases import euro
from pages.contracts_page import ContractsPage
from pages.customers_page import CustomersPage
from pages.dashboard_page import DashboardPage
from pages.quotes_page import NewQuotePage
from pages.vehicles_page import VehiclesPage


@pytest.mark.smoke
@pytest.mark.regression
@pytest.mark.empty_db
def test_full_lease_lifecycle(admin_page: Page) -> None:
    customer = customer_data()
    # 40,000.00 / 48 months / 30,000 km: RV 40% - 2 x 3 steps = 34% -> 13,600
    # depreciation 26,400 / 48 = 550.00; interest 26,800 x 5% / 12 = 111.67; service 50.00 = 711.67
    vehicle = vehicle_data(price="40000.00", fuel_type="Electric")
    vehicle_label = f"{vehicle['make']} {vehicle['model']} ({vehicle['year']})"

    # 1. empty start
    dashboard = DashboardPage(admin_page).open()
    expect(dashboard.customers_count).to_have_text("0")
    expect(dashboard.active_contracts_count).to_have_text("0")

    # 2. new customer
    dashboard.header.customers_link.click()
    customers = CustomersPage(admin_page).click_new().fill_from(customer).save()
    expect(customers.flash.success).to_have_text(f"Customer {customer['name']} created")

    # 3. new vehicle
    customers.header.vehicles_link.click()
    vehicles = VehiclesPage(admin_page).click_new().fill_from(vehicle).save()
    expect(vehicles.flash.success).to_have_text(f"Vehicle {vehicle_label} created")

    # 4. quote, started from the customer row
    vehicles.header.customers_link.click()
    CustomersPage(admin_page).row(customer["name"]).get_by_test_id("quote-customer-button").click()
    quote = NewQuotePage(admin_page)
    expect(quote.customer_select.locator("option:checked")).to_have_text(customer["name"])
    quote.fill(vehicle=vehicle_label, term_months=48, km_per_year=30000)
    expect(quote.preview_rv).to_have_text("34")
    expect(quote.preview_residual).to_have_text(euro("13600"))
    expect(quote.preview_monthly).to_have_text("€711.67")

    detail = quote.save()
    expect(detail.flash.success).to_have_text("Quote Q-00001 created")
    expect(detail.monthly).to_have_text("€711.67")
    expect(detail.status).to_have_text("Open")

    # 5. convert to contract
    contract = detail.convert()
    expect(contract.flash.success).to_have_text("Contract C-00001 created")
    expect(contract.status).to_have_text("Active")
    expect(contract.customer).to_have_text(customer["name"])
    expect(contract.vehicle).to_have_text(vehicle_label)
    expect(contract.monthly).to_have_text("€711.67")
    expect(contract.start_date).to_have_text(date.today().isoformat())

    contract.header.dashboard_link.click()
    expect(dashboard.customers_count).to_have_text("1")
    expect(dashboard.vehicles_count).to_have_text("1")
    expect(dashboard.open_quotes_count).to_have_text("0")
    expect(dashboard.active_contracts_count).to_have_text("1")

    # 6. terminate the contract
    dashboard.active_contracts_tile.click()
    contracts = ContractsPage(admin_page)
    expect(contracts.rows).to_have_count(1)
    contract = contracts.open_contract("C-00001")
    contract.terminate("Lease ended early by mutual agreement")
    expect(contract.status).to_have_text("Terminated")

    # 7. dashboard reflects the end of the contract
    contract.header.dashboard_link.click()
    expect(dashboard.active_contracts_count).to_have_text("0")
