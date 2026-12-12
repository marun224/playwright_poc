"""Shared fixtures for the app tests: each test gets an app on a fresh temporary SQLite file.

The app seeds 2 users + sample data (12 customers, 6 vehicles) on start-up.
"""

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(
        database_url=f"sqlite:///{(tmp_path / 'test.db').as_posix()}",
        secret_key="test-secret",
        enable_test_api=True,
    )


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    """Anonymous client (not logged in)."""
    with TestClient(create_app(settings)) as c:
        yield c


def _login(client: TestClient, username: str, password: str) -> TestClient:
    response = client.post("/api/auth/login", json={"username": username, "password": password})
    assert response.status_code == 200, response.text
    return client


@pytest.fixture
def admin(client: TestClient) -> TestClient:
    return _login(client, "admin", "admin123")


@pytest.fixture
def viewer(client: TestClient) -> TestClient:
    return _login(client, "viewer", "viewer123")


@pytest.fixture
def golf_id(admin: TestClient) -> int:
    """Id of the seeded VW Golf (price 30,000)."""
    vehicles = admin.get("/api/vehicles").json()
    return next(v["id"] for v in vehicles if v["model"] == "Golf")


@pytest.fixture
def acme_id(admin: TestClient) -> int:
    """Id of the seeded customer Acme Logistics."""
    return int(admin.get("/api/customers", params={"q": "Acme"}).json()["items"][0]["id"])
