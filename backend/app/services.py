"""Business rules shared by the HTML pages and the JSON API.

Every function takes plain input (dicts from forms or JSON) and raises:
    ValidationFailed(errors)  - field -> message; shown next to form fields / returned as 422
    NotFound                  - 404
    Conflict(message)         - business rule broken; 409
"""

import calendar
import csv
import io
import math
import re
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.calculation import MAX_KM, MIN_KM, CalculationError, LeaseResult, calculate
from app.models import (
    CONTRACT_ACTIVE,
    CONTRACT_TERMINATED,
    FUEL_TYPES,
    QUOTE_CONVERTED,
    QUOTE_OPEN,
    TERMS,
    Contract,
    Customer,
    Quote,
    Vehicle,
)

PAGE_SIZE = 10
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_RE = re.compile(r"^[0-9+\-() ]*$")
MIN_YEAR = 2000
VEHICLE_CSV_COLUMNS = ["make", "model", "year", "fuel_type", "price"]


class ServiceError(Exception):
    pass


class ValidationFailed(ServiceError):
    def __init__(self, errors: dict[str, str]) -> None:
        super().__init__("Validation failed")
        self.errors = errors


class NotFound(ServiceError):
    pass


class Conflict(ServiceError):
    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


@dataclass
class Page[T]:
    items: list[T]
    total: int
    page: int
    size: int

    @property
    def pages(self) -> int:
        return max(1, math.ceil(self.total / self.size))


@dataclass
class ImportResult:
    imported: int = 0
    errors: list[str] = field(default_factory=list)


# ---------------------------------------------------------------- helpers


def _text(data: dict[str, Any], key: str) -> str:
    value = data.get(key)
    return "" if value is None else str(value).strip()


def _int(value: Any) -> int | None:
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return None


def _decimal(value: Any) -> Decimal | None:
    try:
        number = Decimal(str(value).strip())
    except (InvalidOperation, ValueError):
        return None
    return number if number.is_finite() else None


def add_months(start: date, months: int) -> date:
    month_index = start.month - 1 + months
    year = start.year + month_index // 12
    month = month_index % 12 + 1
    day = min(start.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def _get[T](session: Session, model: type[T], obj_id: int) -> T:
    obj = session.get(model, obj_id)
    if obj is None:
        raise NotFound(f"{model.__name__} {obj_id} not found")
    return obj


# ---------------------------------------------------------------- customers


def _validate_customer(
    session: Session, data: dict[str, Any], customer_id: int | None = None
) -> dict[str, str]:
    errors: dict[str, str] = {}
    clean = {k: _text(data, k) for k in ("name", "email", "phone", "city")}

    if not clean["name"]:
        errors["name"] = "Name is required"
    elif not 2 <= len(clean["name"]) <= 100:
        errors["name"] = "Name must be 2-100 characters"

    clean["email"] = clean["email"].lower()
    if not clean["email"]:
        errors["email"] = "Email is required"
    elif not EMAIL_RE.match(clean["email"]) or len(clean["email"]) > 120:
        errors["email"] = "Enter a valid email address"
    else:
        query = select(Customer.id).where(Customer.email == clean["email"])
        if customer_id is not None:
            query = query.where(Customer.id != customer_id)
        if session.scalar(query) is not None:
            errors["email"] = "A customer with this email already exists"

    if not PHONE_RE.match(clean["phone"]) or len(clean["phone"]) > 30:
        errors["phone"] = "Phone may contain only digits, spaces and + - ( )"
    if len(clean["city"]) > 60:
        errors["city"] = "City must be at most 60 characters"

    if errors:
        raise ValidationFailed(errors)
    return clean


def list_customers(
    session: Session, q: str = "", page: int = 1, size: int = PAGE_SIZE
) -> Page[Customer]:
    query = select(Customer)
    if q.strip():
        like = f"%{q.strip()}%"
        query = query.where(
            or_(Customer.name.ilike(like), Customer.email.ilike(like), Customer.city.ilike(like))
        )
    total = session.scalar(select(func.count()).select_from(query.subquery())) or 0
    page = max(1, page)
    items = session.scalars(
        query.order_by(Customer.name, Customer.id).offset((page - 1) * size).limit(size)
    ).all()
    return Page(items=list(items), total=total, page=page, size=size)


def all_customers(session: Session) -> list[Customer]:
    return list(session.scalars(select(Customer).order_by(Customer.name)).all())


def get_customer(session: Session, customer_id: int) -> Customer:
    return _get(session, Customer, customer_id)


def create_customer(session: Session, data: dict[str, Any]) -> Customer:
    customer = Customer(**_validate_customer(session, data))
    session.add(customer)
    session.commit()
    return customer


def update_customer(session: Session, customer_id: int, data: dict[str, Any]) -> Customer:
    customer = get_customer(session, customer_id)
    for key, value in _validate_customer(session, data, customer_id).items():
        setattr(customer, key, value)
    session.commit()
    return customer


def delete_customer(session: Session, customer_id: int) -> None:
    customer = get_customer(session, customer_id)
    if session.scalar(select(Quote.id).where(Quote.customer_id == customer_id).limit(1)):
        raise Conflict("Customer has quotes and cannot be deleted")
    session.delete(customer)
    session.commit()


# ---------------------------------------------------------------- vehicles


def _validate_vehicle(data: dict[str, Any]) -> dict[str, Any]:
    errors: dict[str, str] = {}
    make, model, fuel = _text(data, "make"), _text(data, "model"), _text(data, "fuel_type")
    year, price = _int(data.get("year")), _decimal(data.get("price"))
    max_year = date.today().year + 1

    if not make:
        errors["make"] = "Make is required"
    elif len(make) > 50:
        errors["make"] = "Make must be at most 50 characters"
    if not model:
        errors["model"] = "Model is required"
    elif len(model) > 50:
        errors["model"] = "Model must be at most 50 characters"
    if year is None or not MIN_YEAR <= year <= max_year:
        errors["year"] = f"Year must be between {MIN_YEAR} and {max_year}"
    if fuel not in FUEL_TYPES:
        errors["fuel_type"] = "Select a fuel type"
    if price is None or price <= 0 or price > 1_000_000:
        errors["price"] = "Price must be greater than 0 and at most 1,000,000"
    elif price.as_tuple().exponent < -2:  # type: ignore[operator]
        errors["price"] = "Price can have at most 2 decimals"

    if errors:
        raise ValidationFailed(errors)
    return {"make": make, "model": model, "year": year, "fuel_type": fuel, "price": price}


def list_vehicles(session: Session, fuel_type: str = "") -> list[Vehicle]:
    query = select(Vehicle).order_by(Vehicle.make, Vehicle.model, Vehicle.id)
    if fuel_type:
        query = query.where(Vehicle.fuel_type == fuel_type)
    return list(session.scalars(query).all())


def get_vehicle(session: Session, vehicle_id: int) -> Vehicle:
    return _get(session, Vehicle, vehicle_id)


def create_vehicle(session: Session, data: dict[str, Any]) -> Vehicle:
    vehicle = Vehicle(**_validate_vehicle(data))
    session.add(vehicle)
    session.commit()
    return vehicle


def update_vehicle(session: Session, vehicle_id: int, data: dict[str, Any]) -> Vehicle:
    vehicle = get_vehicle(session, vehicle_id)
    for key, value in _validate_vehicle(data).items():
        setattr(vehicle, key, value)
    session.commit()
    return vehicle


def delete_vehicle(session: Session, vehicle_id: int) -> None:
    vehicle = get_vehicle(session, vehicle_id)
    if session.scalar(select(Quote.id).where(Quote.vehicle_id == vehicle_id).limit(1)):
        raise Conflict("Vehicle is used in quotes and cannot be deleted")
    session.delete(vehicle)
    session.commit()


def export_vehicles_csv(session: Session) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(VEHICLE_CSV_COLUMNS)
    for v in list_vehicles(session):
        writer.writerow([v.make, v.model, v.year, v.fuel_type, f"{v.price:.2f}"])
    return buffer.getvalue()


def import_vehicles_csv(session: Session, content: str) -> ImportResult:
    """Import valid rows; collect a message for every invalid row (row 1 is the header)."""
    reader = csv.DictReader(io.StringIO(content.lstrip("﻿")))
    header = [h.strip() for h in (reader.fieldnames or [])]
    if header != VEHICLE_CSV_COLUMNS:
        raise ValidationFailed({"file": f"CSV header must be: {','.join(VEHICLE_CSV_COLUMNS)}"})
    result = ImportResult()
    for row_number, row in enumerate(reader, start=2):
        try:
            session.add(Vehicle(**_validate_vehicle(row)))
            result.imported += 1
        except ValidationFailed as exc:
            result.errors.append(f"Row {row_number}: {'; '.join(exc.errors.values())}")
    if result.imported == 0 and not result.errors:
        raise ValidationFailed({"file": "The CSV file has no data rows"})
    session.commit()
    return result


# ---------------------------------------------------------------- quotes


def preview(data: dict[str, Any]) -> LeaseResult:
    """Calculate without saving. Input: price, term_months, km_per_year."""
    price = _decimal(data.get("price"))
    term, km = _int(data.get("term_months")), _int(data.get("km_per_year"))
    if price is None or term is None or km is None:
        raise ValidationFailed({"input": "price, term_months and km_per_year must be numbers"})
    try:
        return calculate(price, term, km)
    except CalculationError as exc:
        raise ValidationFailed({"input": str(exc)}) from exc


def _validate_quote(session: Session, data: dict[str, Any]) -> tuple[Customer, Vehicle, int, int]:
    errors: dict[str, str] = {}
    customer_id, vehicle_id = _int(data.get("customer_id")), _int(data.get("vehicle_id"))
    term, km = _int(data.get("term_months")), _int(data.get("km_per_year"))

    customer = session.get(Customer, customer_id) if customer_id else None
    vehicle = session.get(Vehicle, vehicle_id) if vehicle_id else None
    if customer is None:
        errors["customer_id"] = "Select a customer"
    if vehicle is None:
        errors["vehicle_id"] = "Select a vehicle"
    if term not in TERMS:
        errors["term_months"] = "Select a term"
    if km is None or not MIN_KM <= km <= MAX_KM:
        errors["km_per_year"] = f"Km per year must be between {MIN_KM:,} and {MAX_KM:,}"
    if errors:
        raise ValidationFailed(errors)
    assert customer and vehicle and term and km
    return customer, vehicle, term, km


def create_quote(session: Session, data: dict[str, Any]) -> Quote:
    customer, vehicle, term, km = _validate_quote(session, data)
    result = calculate(vehicle.price, term, km)
    quote = Quote(
        customer_id=customer.id,
        vehicle_id=vehicle.id,
        term_months=term,
        km_per_year=km,
        price=vehicle.price,
        monthly_rental=result.monthly_rental,
        status=QUOTE_OPEN,
    )
    session.add(quote)
    session.commit()
    return quote


def list_quotes(session: Session, status: str = "") -> list[Quote]:
    query = select(Quote).order_by(Quote.id.desc())
    if status:
        query = query.where(Quote.status == status)
    return list(session.scalars(query).unique().all())


def get_quote(session: Session, quote_id: int) -> Quote:
    return _get(session, Quote, quote_id)


def quote_breakdown(quote: Quote) -> LeaseResult:
    return calculate(quote.price, quote.term_months, quote.km_per_year)


def contract_for_quote(session: Session, quote_id: int) -> Contract | None:
    return session.scalar(select(Contract).where(Contract.quote_id == quote_id))


def convert_quote(session: Session, quote_id: int, start: date | None = None) -> Contract:
    quote = get_quote(session, quote_id)
    if quote.status != QUOTE_OPEN:
        raise Conflict("Only open quotes can be converted")
    start = start or date.today()
    contract = Contract(
        quote_id=quote.id,
        customer_id=quote.customer_id,
        vehicle_id=quote.vehicle_id,
        term_months=quote.term_months,
        km_per_year=quote.km_per_year,
        monthly_rental=quote.monthly_rental,
        start_date=start,
        end_date=add_months(start, quote.term_months),
        status=CONTRACT_ACTIVE,
    )
    quote.status = QUOTE_CONVERTED
    session.add(contract)
    session.commit()
    return contract


# ---------------------------------------------------------------- contracts


def list_contracts(session: Session, status: str = "") -> list[Contract]:
    query = select(Contract).order_by(Contract.id.desc())
    if status:
        query = query.where(Contract.status == status)
    return list(session.scalars(query).unique().all())


def get_contract(session: Session, contract_id: int) -> Contract:
    return _get(session, Contract, contract_id)


def terminate_contract(session: Session, contract_id: int, data: dict[str, Any]) -> Contract:
    contract = get_contract(session, contract_id)
    if contract.status != CONTRACT_ACTIVE:
        raise Conflict("Contract is already terminated")
    reason = _text(data, "reason")
    if not reason:
        raise ValidationFailed({"reason": "Enter a termination reason"})
    if len(reason) > 200:
        raise ValidationFailed({"reason": "Reason must be at most 200 characters"})
    contract.status = CONTRACT_TERMINATED
    contract.terminated_on = date.today()
    contract.termination_reason = reason
    session.commit()
    return contract


# ---------------------------------------------------------------- dashboard


def dashboard_counts(session: Session) -> dict[str, int]:
    def count(model: type, *where: Any) -> int:
        return session.scalar(select(func.count()).select_from(model).where(*where)) or 0

    return {
        "customers": count(Customer),
        "vehicles": count(Vehicle),
        "open_quotes": count(Quote, Quote.status == QUOTE_OPEN),
        "active_contracts": count(Contract, Contract.status == CONTRACT_ACTIVE),
    }
