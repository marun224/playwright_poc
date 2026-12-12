"""API authentication and authorisation (no browser: Playwright APIRequestContext only)."""

from collections.abc import Callable
from typing import Any

import pytest

from api.client import ApiClient
from config import ADMIN, VIEWER, User

pytestmark = pytest.mark.api

READ_ENDPOINTS = [
    "/api/auth/me",
    "/api/dashboard",
    "/api/customers",
    "/api/customers/1",
    "/api/vehicles",
    "/api/quotes",
    "/api/contracts",
]

# (method, path, body) for every write endpoint
WRITE_ENDPOINTS = [
    ("POST", "/api/customers", {"name": "X Corp", "email": "x@x.example"}),
    ("PUT", "/api/customers/1", {"name": "X Corp", "email": "x@x.example"}),
    ("DELETE", "/api/customers/1", None),
    ("POST", "/api/vehicles", {"make": "Kia", "model": "Niro", "year": 2026,
                               "fuel_type": "Electric", "price": "1"}),
    ("PUT", "/api/vehicles/1", {"make": "Kia"}),
    ("DELETE", "/api/vehicles/1", None),
    ("POST", "/api/quotes", {"customer_id": 1, "vehicle_id": 1, "term_months": 36,
                             "km_per_year": 20000}),
    ("POST", "/api/quotes/1/convert", None),
    ("POST", "/api/contracts/1/terminate", {"reason": "x"}),
]  # fmt: skip


@pytest.mark.parametrize("user", [ADMIN, VIEWER], ids=lambda u: u.username)
def test_login_returns_user(anon_api: ApiClient, user: User) -> None:
    body = anon_api.login(user.username, user.password)

    assert body["username"] == user.username
    assert body["role"] == user.role
    assert anon_api.me()["full_name"] == user.full_name


@pytest.mark.parametrize(
    ("username", "password"), [("admin", "wrong"), ("nobody", "admin123"), ("", "")]
)
def test_login_rejected(anon_api: ApiClient, username: str, password: str) -> None:
    response = anon_api.request.post(
        "/api/auth/login", data={"username": username, "password": password}
    )

    assert response.status == 401
    assert response.json() == {"detail": "Invalid username or password"}


@pytest.mark.parametrize("path", READ_ENDPOINTS)
def test_read_endpoints_need_login(anon_api: ApiClient, path: str) -> None:
    response = anon_api.request.get(path)

    assert response.status == 401
    assert response.json() == {"detail": "Not authenticated"}


def test_logout_ends_api_session(anon_api: ApiClient) -> None:
    anon_api.login(ADMIN.username, ADMIN.password)

    anon_api.logout()

    assert anon_api.request.get("/api/auth/me").status == 401


@pytest.mark.viewer
@pytest.mark.parametrize("path", READ_ENDPOINTS)
def test_viewer_can_read(api_as: Callable[[User], ApiClient], path: str) -> None:
    assert api_as(VIEWER).request.get(path).status == 200


@pytest.mark.viewer
@pytest.mark.parametrize(
    ("method", "path", "body"), WRITE_ENDPOINTS, ids=[f"{m} {p}" for m, p, _ in WRITE_ENDPOINTS]
)
def test_viewer_cannot_write(
    api_as: Callable[[User], ApiClient],
    api: ApiClient,
    method: str,
    path: str,
    body: dict[str, Any] | None,
) -> None:
    viewer = api_as(VIEWER)
    before = api.dashboard()

    response = viewer.request.fetch(path, method=method, data=body)

    assert response.status == 403
    assert response.json() == {"detail": "You do not have permission to do this"}
    assert api.dashboard() == before  # nothing changed


@pytest.mark.viewer
def test_viewer_can_use_preview(api_as: Callable[[User], ApiClient]) -> None:
    response = api_as(VIEWER).preview("30000", 36, 20000)

    assert response.status == 200
    assert response.json()["monthly_rental"] == "559.17"
