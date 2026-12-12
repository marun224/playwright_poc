"""Thin wrapper around Playwright's APIRequestContext for the LeaseFlow Lite JSON API.

Used to set up test data quickly (much faster than clicking through the UI) and by the API tests.
Methods raise ApiError when the status code is not the expected one, so setup failures are obvious.
"""

from typing import Any

from playwright.sync_api import APIRequestContext, APIResponse


class ApiError(AssertionError):
    pass


class ApiClient:
    def __init__(self, request: APIRequestContext) -> None:
        self.request = request

    # ------------------------------------------------------------ helpers

    @staticmethod
    def check(response: APIResponse, expected: int = 200) -> APIResponse:
        if response.status != expected:
            raise ApiError(
                f"{response.request.method} {response.url} -> {response.status}, "
                f"expected {expected}: {response.text()[:500]}"
            )
        return response

    def _json(self, response: APIResponse, expected: int = 200) -> Any:
        return self.check(response, expected).json()

    # ------------------------------------------------------------ test support

    def reset(self) -> dict[str, Any]:
        """Empty database (only the two users)."""
        return self._json(self.request.post("/api/test/reset"))

    def seed(self) -> dict[str, Any]:
        """Reset + sample data (12 customers, 6 vehicles)."""
        return self._json(self.request.post("/api/test/seed"))

    # ------------------------------------------------------------ auth

    def login(self, username: str, password: str) -> dict[str, Any]:
        response = self.request.post(
            "/api/auth/login", data={"username": username, "password": password}
        )
        return self._json(response)

    def logout(self) -> None:
        self.check(self.request.post("/api/auth/logout"))

    def me(self) -> dict[str, Any]:
        return self._json(self.request.get("/api/auth/me"))

    def dashboard(self) -> dict[str, int]:
        return self._json(self.request.get("/api/dashboard"))

    # ------------------------------------------------------------ customers

    def list_customers(self, q: str = "", page: int = 1, size: int = 10) -> dict[str, Any]:
        params = {"q": q, "page": page, "size": size}
        return self._json(self.request.get("/api/customers", params=params))

    def create_customer(self, data: dict[str, Any]) -> dict[str, Any]:
        return self._json(self.request.post("/api/customers", data=data), 201)

    def get_customer(self, customer_id: int) -> dict[str, Any]:
        return self._json(self.request.get(f"/api/customers/{customer_id}"))

    def find_customer(self, name: str) -> dict[str, Any] | None:
        items = self.list_customers(q=name, size=100)["items"]
        return next((c for c in items if c["name"] == name), None)

    def delete_customer(self, customer_id: int) -> None:
        self.check(self.request.delete(f"/api/customers/{customer_id}"), 204)

    # ------------------------------------------------------------ vehicles

    def list_vehicles(self, fuel_type: str = "") -> list[dict[str, Any]]:
        params = {"fuel_type": fuel_type}
        return self._json(self.request.get("/api/vehicles", params=params))

    def create_vehicle(self, data: dict[str, Any]) -> dict[str, Any]:
        return self._json(self.request.post("/api/vehicles", data=data), 201)

    def vehicle_by_model(self, model: str) -> dict[str, Any]:
        return next(v for v in self.list_vehicles() if v["model"] == model)

    # ------------------------------------------------------------ quotes & contracts

    def preview(self, price: str, term_months: int, km_per_year: int) -> APIResponse:
        """Raw response, so tests can check error status codes too."""
        data = {"price": price, "term_months": term_months, "km_per_year": km_per_year}
        return self.request.post("/api/quotes/preview", data=data)

    def create_quote(
        self, customer_id: int, vehicle_id: int, term_months: int = 36, km_per_year: int = 20000
    ) -> dict[str, Any]:
        data = {
            "customer_id": customer_id,
            "vehicle_id": vehicle_id,
            "term_months": term_months,
            "km_per_year": km_per_year,
        }
        return self._json(self.request.post("/api/quotes", data=data), 201)

    def convert_quote(self, quote_id: int) -> dict[str, Any]:
        return self._json(self.request.post(f"/api/quotes/{quote_id}/convert"), 201)

    def terminate_contract(self, contract_id: int, reason: str) -> dict[str, Any]:
        response = self.request.post(
            f"/api/contracts/{contract_id}/terminate", data={"reason": reason}
        )
        return self._json(response)

    def get_contract(self, contract_id: int) -> dict[str, Any]:
        return self._json(self.request.get(f"/api/contracts/{contract_id}"))
