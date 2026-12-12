"""JSON API (prefix /api). Uses the same session cookie as the pages.

Errors: 401 not logged in · 403 viewer write · 404 not found · 409 business rule ·
422 {"detail": "Validation failed", "errors": {field: message}}
"""

from typing import Any

from fastapi import APIRouter, Body, Request, Response
from fastapi.responses import JSONResponse

from app import __version__, services
from app.deps import AdminUser, CurrentUser, DbSession, authenticate, login_session
from app.models import Contract, Customer, Quote, User, Vehicle

router = APIRouter(prefix="/api", tags=["api"])

JsonBody = Body(default_factory=dict)


# ---------------------------------------------------------------- serializers


def user_json(u: User) -> dict[str, Any]:
    return {"id": u.id, "username": u.username, "full_name": u.full_name, "role": u.role}


def customer_json(c: Customer) -> dict[str, Any]:
    return {"id": c.id, "name": c.name, "email": c.email, "phone": c.phone, "city": c.city}


def vehicle_json(v: Vehicle) -> dict[str, Any]:
    return {
        "id": v.id,
        "make": v.make,
        "model": v.model,
        "year": v.year,
        "fuel_type": v.fuel_type,
        "price": f"{v.price:.2f}",
    }


def quote_json(q: Quote) -> dict[str, Any]:
    return {
        "id": q.id,
        "number": q.number,
        "customer_id": q.customer_id,
        "customer_name": q.customer.name,
        "vehicle_id": q.vehicle_id,
        "vehicle_label": q.vehicle.label,
        "term_months": q.term_months,
        "km_per_year": q.km_per_year,
        "price": f"{q.price:.2f}",
        "monthly_rental": f"{q.monthly_rental:.2f}",
        "status": q.status,
    }


def contract_json(c: Contract) -> dict[str, Any]:
    return {
        "id": c.id,
        "number": c.number,
        "quote_id": c.quote_id,
        "customer_id": c.customer_id,
        "customer_name": c.customer.name,
        "vehicle_id": c.vehicle_id,
        "vehicle_label": c.vehicle.label,
        "term_months": c.term_months,
        "km_per_year": c.km_per_year,
        "monthly_rental": f"{c.monthly_rental:.2f}",
        "start_date": c.start_date.isoformat(),
        "end_date": c.end_date.isoformat(),
        "status": c.status,
        "terminated_on": c.terminated_on.isoformat() if c.terminated_on else None,
        "termination_reason": c.termination_reason,
    }


# ---------------------------------------------------------------- health & auth


@router.get("/health")
def health(request: Request) -> JSONResponse:
    db_ok = request.app.state.db.is_healthy()
    body = {
        "status": "ok" if db_ok else "error",
        "database": "ok" if db_ok else "error",
        "version": __version__,
    }
    return JSONResponse(body, status_code=200 if db_ok else 503)


@router.post("/auth/login")
def api_login(request: Request, db: DbSession, data: dict[str, Any] = JsonBody) -> Response:
    user = authenticate(db, str(data.get("username", "")), str(data.get("password", "")))
    if user is None:
        return JSONResponse({"detail": "Invalid username or password"}, status_code=401)
    login_session(request, user)
    return JSONResponse(user_json(user))


@router.post("/auth/logout")
def api_logout(request: Request) -> dict[str, str]:
    request.session.clear()
    return {"detail": "Logged out"}


@router.get("/auth/me")
def api_me(user: CurrentUser) -> dict[str, Any]:
    return user_json(user)


@router.get("/dashboard")
def api_dashboard(db: DbSession, user: CurrentUser) -> dict[str, int]:
    return services.dashboard_counts(db)


# ---------------------------------------------------------------- customers


@router.get("/customers")
def api_customers(
    db: DbSession, user: CurrentUser, q: str = "", page: int = 1, size: int = 10
) -> dict[str, Any]:
    result = services.list_customers(db, q=q, page=page, size=max(1, min(size, 100)))
    return {
        "items": [customer_json(c) for c in result.items],
        "total": result.total,
        "page": result.page,
        "size": result.size,
        "pages": result.pages,
    }


@router.post("/customers", status_code=201)
def api_create_customer(
    db: DbSession, user: AdminUser, data: dict[str, Any] = JsonBody
) -> dict[str, Any]:
    return customer_json(services.create_customer(db, data))


@router.get("/customers/{customer_id}")
def api_get_customer(customer_id: int, db: DbSession, user: CurrentUser) -> dict[str, Any]:
    return customer_json(services.get_customer(db, customer_id))


@router.put("/customers/{customer_id}")
def api_update_customer(
    customer_id: int, db: DbSession, user: AdminUser, data: dict[str, Any] = JsonBody
) -> dict[str, Any]:
    return customer_json(services.update_customer(db, customer_id, data))


@router.delete("/customers/{customer_id}", status_code=204)
def api_delete_customer(customer_id: int, db: DbSession, user: AdminUser) -> Response:
    services.delete_customer(db, customer_id)
    return Response(status_code=204)


# ---------------------------------------------------------------- vehicles


@router.get("/vehicles")
def api_vehicles(db: DbSession, user: CurrentUser, fuel_type: str = "") -> list[dict[str, Any]]:
    return [vehicle_json(v) for v in services.list_vehicles(db, fuel_type=fuel_type)]


@router.post("/vehicles", status_code=201)
def api_create_vehicle(
    db: DbSession, user: AdminUser, data: dict[str, Any] = JsonBody
) -> dict[str, Any]:
    return vehicle_json(services.create_vehicle(db, data))


@router.get("/vehicles/{vehicle_id}")
def api_get_vehicle(vehicle_id: int, db: DbSession, user: CurrentUser) -> dict[str, Any]:
    return vehicle_json(services.get_vehicle(db, vehicle_id))


@router.put("/vehicles/{vehicle_id}")
def api_update_vehicle(
    vehicle_id: int, db: DbSession, user: AdminUser, data: dict[str, Any] = JsonBody
) -> dict[str, Any]:
    return vehicle_json(services.update_vehicle(db, vehicle_id, data))


@router.delete("/vehicles/{vehicle_id}", status_code=204)
def api_delete_vehicle(vehicle_id: int, db: DbSession, user: AdminUser) -> Response:
    services.delete_vehicle(db, vehicle_id)
    return Response(status_code=204)


# ---------------------------------------------------------------- quotes


@router.post("/quotes/preview")
def api_quote_preview(user: CurrentUser, data: dict[str, Any] = JsonBody) -> dict[str, Any]:
    return services.preview(data).as_dict()


@router.get("/quotes")
def api_quotes(db: DbSession, user: CurrentUser, status: str = "") -> list[dict[str, Any]]:
    return [quote_json(q) for q in services.list_quotes(db, status=status)]


@router.post("/quotes", status_code=201)
def api_create_quote(
    db: DbSession, user: AdminUser, data: dict[str, Any] = JsonBody
) -> dict[str, Any]:
    return quote_json(services.create_quote(db, data))


@router.get("/quotes/{quote_id}")
def api_get_quote(quote_id: int, db: DbSession, user: CurrentUser) -> dict[str, Any]:
    quote = services.get_quote(db, quote_id)
    return {**quote_json(quote), "breakdown": services.quote_breakdown(quote).as_dict()}


@router.post("/quotes/{quote_id}/convert", status_code=201)
def api_convert_quote(quote_id: int, db: DbSession, user: AdminUser) -> dict[str, Any]:
    return contract_json(services.convert_quote(db, quote_id))


# ---------------------------------------------------------------- contracts


@router.get("/contracts")
def api_contracts(db: DbSession, user: CurrentUser, status: str = "") -> list[dict[str, Any]]:
    return [contract_json(c) for c in services.list_contracts(db, status=status)]


@router.get("/contracts/{contract_id}")
def api_get_contract(contract_id: int, db: DbSession, user: CurrentUser) -> dict[str, Any]:
    return contract_json(services.get_contract(db, contract_id))


@router.post("/contracts/{contract_id}/terminate")
def api_terminate_contract(
    contract_id: int, db: DbSession, user: AdminUser, data: dict[str, Any] = JsonBody
) -> dict[str, Any]:
    return contract_json(services.terminate_contract(db, contract_id, data))
