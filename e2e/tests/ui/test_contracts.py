"""Contract list and the terminate <dialog> (a modal, not a native browser dialog)."""

from datetime import date
from typing import Any

import pytest
from playwright.sync_api import Page, expect

from api.client import ApiClient
from config import Seed
from pages.contracts_page import ContractDetailPage, ContractsPage

pytestmark = pytest.mark.regression


def test_contract_detail(admin_page: Page, active_contract: dict[str, Any]) -> None:
    contract = ContractDetailPage(admin_page).open_id(active_contract["id"])

    expect(contract.number).to_have_text("C-00001")
    expect(contract.customer).to_have_text(Seed.FIRST_CUSTOMER)
    expect(contract.vehicle).to_have_text(Seed.GOLF)
    expect(contract.start_date).to_have_text(date.today().isoformat())
    expect(contract.end_date).to_have_text(active_contract["end_date"])
    expect(contract.terminate_dialog).to_be_hidden()


def test_terminate_contract(
    admin_page: Page, active_contract: dict[str, Any], api: ApiClient
) -> None:
    contract = ContractDetailPage(admin_page).open_id(active_contract["id"])

    contract.terminate("Vehicle written off")

    expect(contract.flash.success).to_have_text("Contract C-00001 terminated")
    expect(contract.status).to_have_text("Terminated")
    expect(contract.termination_reason).to_have_text("Vehicle written off")
    expect(contract.terminated_on).to_have_text(date.today().isoformat())
    expect(contract.terminate_button).to_have_count(0)
    assert api.get_contract(active_contract["id"])["status"] == "Terminated"


def test_cancel_terminate_dialog(admin_page: Page, active_contract: dict[str, Any]) -> None:
    contract = ContractDetailPage(admin_page).open_id(active_contract["id"])

    contract.open_terminate_dialog()
    expect(contract.terminate_dialog).to_be_visible()
    expect(contract.reason_input).to_be_focused()  # <dialog> focuses the first field
    contract.reason_input.fill("changed my mind")
    contract.cancel_terminate()

    expect(contract.terminate_dialog).to_be_hidden()
    expect(contract.status).to_have_text("Active")


def test_close_terminate_dialog_with_escape(
    admin_page: Page, active_contract: dict[str, Any]
) -> None:
    contract = ContractDetailPage(admin_page).open_id(active_contract["id"])
    contract.open_terminate_dialog()

    admin_page.keyboard.press("Escape")

    expect(contract.terminate_dialog).to_be_hidden()


def test_terminate_without_reason_shows_error_in_dialog(
    admin_page: Page, active_contract: dict[str, Any]
) -> None:
    contract = ContractDetailPage(admin_page).open_id(active_contract["id"])

    contract.terminate("")

    # the server re-renders the page with the dialog open and the error inside it
    expect(contract.terminate_dialog).to_be_visible()
    expect(contract.reason_error).to_have_text("Enter a termination reason")
    expect(contract.status).to_have_text("Active")

    contract.reason_input.fill("Customer moved abroad")
    contract.confirm_terminate_button.click()
    expect(contract.status).to_have_text("Terminated")


def test_contract_list_and_status_filter(
    admin_page: Page, api: ApiClient, acme: dict[str, Any], golf: dict[str, Any]
) -> None:
    first = api.convert_quote(api.create_quote(acme["id"], golf["id"])["id"])
    second = api.convert_quote(api.create_quote(acme["id"], golf["id"], term_months=24)["id"])
    api.terminate_contract(first["id"], "Ended early")

    contracts = ContractsPage(admin_page).open()
    expect(contracts.rows).to_have_count(2)

    contracts.filter_by_status("Active")
    expect(contracts.rows.get_by_test_id("contract-number")).to_have_text([second["number"]])

    contracts.filter_by_status("Terminated")
    expect(contracts.rows.get_by_test_id("contract-number")).to_have_text([first["number"]])

    contracts.open_contract(first["number"])
    expect(ContractDetailPage(admin_page).termination_reason).to_have_text("Ended early")


@pytest.mark.empty_db
def test_no_contracts_message(admin_page: Page) -> None:
    expect(ContractsPage(admin_page).open().empty_message).to_have_text("No contracts found.")
