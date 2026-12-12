"""Quote and contract pages."""

from typing import Any

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, Response

from app import services
from app.deps import AdminUser, CurrentUser, DbSession
from app.models import CONTRACT_ACTIVE, CONTRACT_TERMINATED, QUOTE_CONVERTED, QUOTE_OPEN, TERMS
from app.services import Conflict, ValidationFailed
from app.web import flash, redirect, render

router = APIRouter(include_in_schema=False)


# ---------------------------------------------------------------- quotes


@router.get("/quotes", response_class=HTMLResponse)
def quotes_list(request: Request, db: DbSession, user: CurrentUser, status: str = "") -> Response:
    quotes = services.list_quotes(db, status=status)
    context = {"quotes": quotes, "status": status, "statuses": (QUOTE_OPEN, QUOTE_CONVERTED)}
    return render(request, "quotes/list.html", context)


def _quote_form(
    request: Request,
    db: DbSession,
    values: dict[str, Any],
    errors: dict[str, str],
    status: int = 200,
) -> Response:
    context = {
        "customers": services.all_customers(db),
        "vehicles": services.list_vehicles(db),
        "terms": TERMS,
        "values": values,
        "errors": errors,
    }
    return render(request, "quotes/form.html", context, status_code=status)


@router.get("/quotes/new", response_class=HTMLResponse)
def quote_new(request: Request, db: DbSession, user: AdminUser, customer_id: str = "") -> Response:
    return _quote_form(request, db, {"customer_id": customer_id, "km_per_year": "20000"}, {})


@router.post("/quotes/new", response_class=HTMLResponse)
async def quote_create(request: Request, db: DbSession, user: AdminUser) -> Response:
    values = dict(await request.form())
    try:
        quote = services.create_quote(db, values)
    except ValidationFailed as exc:
        return _quote_form(request, db, values, exc.errors, 422)
    flash(request, f"Quote {quote.number} created")
    return redirect(f"/quotes/{quote.id}")


@router.get("/quotes/{quote_id:int}", response_class=HTMLResponse)
def quote_detail(request: Request, quote_id: int, db: DbSession, user: CurrentUser) -> Response:
    quote = services.get_quote(db, quote_id)
    context = {
        "quote": quote,
        "breakdown": services.quote_breakdown(quote).as_dict(),
        "contract": services.contract_for_quote(db, quote_id),
    }
    return render(request, "quotes/detail.html", context)


@router.post("/quotes/{quote_id:int}/convert")
def quote_convert(request: Request, quote_id: int, db: DbSession, user: AdminUser) -> Response:
    try:
        contract = services.convert_quote(db, quote_id)
    except Conflict as exc:
        flash(request, exc.message, "error")
        return redirect(f"/quotes/{quote_id}")
    flash(request, f"Contract {contract.number} created")
    return redirect(f"/contracts/{contract.id}")


# ---------------------------------------------------------------- contracts


@router.get("/contracts", response_class=HTMLResponse)
def contracts_list(
    request: Request, db: DbSession, user: CurrentUser, status: str = ""
) -> Response:
    contracts = services.list_contracts(db, status=status)
    context = {
        "contracts": contracts,
        "status": status,
        "statuses": (CONTRACT_ACTIVE, CONTRACT_TERMINATED),
    }
    return render(request, "contracts/list.html", context)


def _contract_detail(
    request: Request,
    db: DbSession,
    contract_id: int,
    errors: dict[str, str] | None = None,
) -> Response:
    contract = services.get_contract(db, contract_id)
    context = {"contract": contract, "errors": errors or {}, "open_modal": bool(errors)}
    return render(request, "contracts/detail.html", context, status_code=422 if errors else 200)


@router.get("/contracts/{contract_id:int}", response_class=HTMLResponse)
def contract_detail(
    request: Request, contract_id: int, db: DbSession, user: CurrentUser
) -> Response:
    return _contract_detail(request, db, contract_id)


@router.post("/contracts/{contract_id:int}/terminate", response_class=HTMLResponse)
async def contract_terminate(
    request: Request, contract_id: int, db: DbSession, user: AdminUser
) -> Response:
    values = dict(await request.form())
    try:
        contract = services.terminate_contract(db, contract_id, values)
    except ValidationFailed as exc:
        return _contract_detail(request, db, contract_id, exc.errors)
    except Conflict as exc:
        flash(request, exc.message, "error")
        return redirect(f"/contracts/{contract_id}")
    flash(request, f"Contract {contract.number} terminated")
    return redirect(f"/contracts/{contract_id}")
