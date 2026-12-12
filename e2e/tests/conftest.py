"""Business-data fixtures built on the sample data (created through the API = fast)."""

from typing import Any

import pytest

from api.client import ApiClient
from config import Seed


@pytest.fixture
def acme(api: ApiClient) -> dict[str, Any]:
    """Seeded customer 'Acme Logistics'."""
    customer = api.find_customer(Seed.FIRST_CUSTOMER)
    assert customer is not None
    return customer


@pytest.fixture
def golf(api: ApiClient) -> dict[str, Any]:
    """Seeded vehicle VW Golf, price 30,000."""
    return api.vehicle_by_model("Golf")


@pytest.fixture
def open_quote(api: ApiClient, acme: dict[str, Any], golf: dict[str, Any]) -> dict[str, Any]:
    """Open quote Q-00001: Acme + Golf, 36 months, 20,000 km -> 559.17 / month."""
    return api.create_quote(acme["id"], golf["id"], term_months=36, km_per_year=20000)


@pytest.fixture
def active_contract(api: ApiClient, open_quote: dict[str, Any]) -> dict[str, Any]:
    """Active contract C-00001 converted from the open quote."""
    return api.convert_quote(open_quote["id"])
