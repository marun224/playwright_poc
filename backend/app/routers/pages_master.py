"""Customer and vehicle pages (list, create, edit, delete, CSV import/export)."""

from typing import Any

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, Response
from starlette.datastructures import UploadFile

from app import services
from app.deps import AdminUser, CurrentUser, DbSession
from app.models import FUEL_TYPES
from app.services import Conflict, ValidationFailed
from app.web import flash, redirect, render

router = APIRouter(include_in_schema=False)


# ---------------------------------------------------------------- customers


@router.get("/customers", response_class=HTMLResponse)
def customers_list(
    request: Request, db: DbSession, user: CurrentUser, q: str = "", page: int = 1
) -> Response:
    result = services.list_customers(db, q=q, page=page)
    return render(request, "customers/list.html", {"result": result, "q": q})


@router.get("/customers/new", response_class=HTMLResponse)
def customer_new(request: Request, user: AdminUser) -> Response:
    return render(request, "customers/form.html", {"customer": None, "values": {}, "errors": {}})


@router.post("/customers/new", response_class=HTMLResponse)
async def customer_create(request: Request, db: DbSession, user: AdminUser) -> Response:
    values = dict(await request.form())
    try:
        customer = services.create_customer(db, values)
    except ValidationFailed as exc:
        context = {"customer": None, "values": values, "errors": exc.errors}
        return render(request, "customers/form.html", context, status_code=422)
    flash(request, f"Customer {customer.name} created")
    return redirect("/customers")


@router.get("/customers/{customer_id:int}/edit", response_class=HTMLResponse)
def customer_edit(request: Request, customer_id: int, db: DbSession, user: AdminUser) -> Response:
    customer = services.get_customer(db, customer_id)
    values = {k: getattr(customer, k) for k in ("name", "email", "phone", "city")}
    context = {"customer": customer, "values": values, "errors": {}}
    return render(request, "customers/form.html", context)


@router.post("/customers/{customer_id:int}/edit", response_class=HTMLResponse)
async def customer_update(
    request: Request, customer_id: int, db: DbSession, user: AdminUser
) -> Response:
    customer = services.get_customer(db, customer_id)
    values = dict(await request.form())
    try:
        services.update_customer(db, customer_id, values)
    except ValidationFailed as exc:
        context = {"customer": customer, "values": values, "errors": exc.errors}
        return render(request, "customers/form.html", context, status_code=422)
    flash(request, f"Customer {customer.name} updated")
    return redirect("/customers")


@router.post("/customers/{customer_id:int}/delete")
def customer_delete(request: Request, customer_id: int, db: DbSession, user: AdminUser) -> Response:
    customer = services.get_customer(db, customer_id)
    try:
        services.delete_customer(db, customer_id)
        flash(request, f"Customer {customer.name} deleted")
    except Conflict as exc:
        flash(request, exc.message, "error")
    return redirect("/customers")


# ---------------------------------------------------------------- vehicles


def _vehicle_form(
    request: Request,
    vehicle: object,
    values: dict[str, Any],
    errors: dict[str, str],
    status: int = 200,
) -> Response:
    context = {"vehicle": vehicle, "values": values, "errors": errors, "fuel_types": FUEL_TYPES}
    return render(request, "vehicles/form.html", context, status_code=status)


@router.get("/vehicles", response_class=HTMLResponse)
def vehicles_list(
    request: Request, db: DbSession, user: CurrentUser, fuel_type: str = ""
) -> Response:
    vehicles = services.list_vehicles(db, fuel_type=fuel_type)
    context = {"vehicles": vehicles, "fuel_type": fuel_type, "fuel_types": FUEL_TYPES}
    return render(request, "vehicles/list.html", context)


@router.get("/vehicles/new", response_class=HTMLResponse)
def vehicle_new(request: Request, user: AdminUser) -> Response:
    return _vehicle_form(request, None, {}, {})


@router.post("/vehicles/new", response_class=HTMLResponse)
async def vehicle_create(request: Request, db: DbSession, user: AdminUser) -> Response:
    values = dict(await request.form())
    try:
        vehicle = services.create_vehicle(db, values)
    except ValidationFailed as exc:
        return _vehicle_form(request, None, values, exc.errors, 422)
    flash(request, f"Vehicle {vehicle.label} created")
    return redirect("/vehicles")


@router.get("/vehicles/{vehicle_id:int}/edit", response_class=HTMLResponse)
def vehicle_edit(request: Request, vehicle_id: int, db: DbSession, user: AdminUser) -> Response:
    vehicle = services.get_vehicle(db, vehicle_id)
    values = {k: getattr(vehicle, k) for k in ("make", "model", "year", "fuel_type", "price")}
    return _vehicle_form(request, vehicle, values, {})


@router.post("/vehicles/{vehicle_id:int}/edit", response_class=HTMLResponse)
async def vehicle_update(
    request: Request, vehicle_id: int, db: DbSession, user: AdminUser
) -> Response:
    vehicle = services.get_vehicle(db, vehicle_id)
    values = dict(await request.form())
    try:
        services.update_vehicle(db, vehicle_id, values)
    except ValidationFailed as exc:
        return _vehicle_form(request, vehicle, values, exc.errors, 422)
    flash(request, f"Vehicle {vehicle.label} updated")
    return redirect("/vehicles")


@router.post("/vehicles/{vehicle_id:int}/delete")
def vehicle_delete(request: Request, vehicle_id: int, db: DbSession, user: AdminUser) -> Response:
    vehicle = services.get_vehicle(db, vehicle_id)
    try:
        services.delete_vehicle(db, vehicle_id)
        flash(request, f"Vehicle {vehicle.label} deleted")
    except Conflict as exc:
        flash(request, exc.message, "error")
    return redirect("/vehicles")


@router.get("/vehicles/export.csv")
def vehicles_export(db: DbSession, user: CurrentUser) -> Response:
    return Response(
        services.export_vehicles_csv(db),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="vehicles.csv"'},
    )


@router.get("/vehicles/import", response_class=HTMLResponse)
def vehicles_import_form(request: Request, user: AdminUser) -> Response:
    return render(request, "vehicles/import.html", {"result": None, "errors": {}})


@router.post("/vehicles/import", response_class=HTMLResponse)
async def vehicles_import(request: Request, db: DbSession, user: AdminUser) -> Response:
    form = await request.form()
    upload = form.get("file")
    if not isinstance(upload, UploadFile) or not upload.filename:
        context = {"result": None, "errors": {"file": "Choose a CSV file to upload"}}
        return render(request, "vehicles/import.html", context, status_code=422)
    raw = await upload.read()
    try:
        result = services.import_vehicles_csv(db, raw.decode("utf-8"))
    except UnicodeDecodeError:
        context = {"result": None, "errors": {"file": "The file must be UTF-8 encoded CSV"}}
        return render(request, "vehicles/import.html", context, status_code=422)
    except ValidationFailed as exc:
        context = {"result": None, "errors": exc.errors}
        return render(request, "vehicles/import.html", context, status_code=422)
    return render(request, "vehicles/import.html", {"result": result, "errors": {}})
