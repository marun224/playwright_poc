"""Seed data.

Test users (local development / automation only):
    admin  / admin123   -> role admin  (full access)
    viewer / viewer123  -> role viewer (read-only)

`seed_users` always runs on an empty database. `seed_sample_data` adds a fixed, deterministic set of
customers and vehicles (12 customers so the customer list has 2 pages of 10).
"""

from decimal import Decimal
from functools import cache

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import Base, Database
from app.models import ROLE_ADMIN, ROLE_VIEWER, Customer, User, Vehicle
from app.security import hash_password

TEST_USERS = (
    ("admin", "admin123", "Alex Admin", ROLE_ADMIN),
    ("viewer", "viewer123", "Vera Viewer", ROLE_VIEWER),
)

SAMPLE_CUSTOMERS = (
    ("Acme Logistics", "fleet@acme-logistics.example", "+32 2 555 0101", "Brussels"),
    ("Blue Harbor Foods", "cars@blueharbor.example", "+32 3 555 0102", "Antwerp"),
    ("Cedar Consulting", "office@cedar.example", "+32 9 555 0103", "Ghent"),
    ("Delta Medical", "admin@deltamed.example", "+32 16 555 0104", "Leuven"),
    ("Evergreen Energy", "fleet@evergreen.example", "+32 4 555 0105", "Liege"),
    ("Falcon Security", "ops@falconsec.example", "+32 50 555 0106", "Bruges"),
    ("Granite Builders", "info@granite.example", "+32 11 555 0107", "Hasselt"),
    ("Horizon Travel", "team@horizon.example", "+32 65 555 0108", "Mons"),
    ("Iris Software", "hello@iris-soft.example", "+32 81 555 0109", "Namur"),
    ("Juniper Retail", "fleet@juniper.example", "+32 15 555 0110", "Mechelen"),
    ("Kestrel Pharma", "cars@kestrel.example", "+32 71 555 0111", "Charleroi"),
    ("Lumen Design", "studio@lumen.example", "+32 56 555 0112", "Kortrijk"),
)

SAMPLE_VEHICLES = (
    ("Volkswagen", "Golf", 2026, "Petrol", "30000.00"),
    ("Toyota", "Corolla", 2026, "Hybrid", "32500.00"),
    ("BMW", "320d", 2025, "Diesel", "48900.00"),
    ("Tesla", "Model 3", 2026, "Electric", "42990.00"),
    ("Skoda", "Octavia", 2026, "Diesel", "34750.00"),
    ("Renault", "Clio", 2026, "Petrol", "21900.00"),
)


@cache
def _password_hash(password: str) -> str:
    # hashing is deliberately slow; cache so tests that create many apps stay fast
    return hash_password(password)


def seed_users(session: Session) -> None:
    if session.scalar(select(User).limit(1)) is not None:
        return
    for username, password, full_name, role in TEST_USERS:
        session.add(
            User(
                username=username,
                full_name=full_name,
                role=role,
                password_hash=_password_hash(password),
            )
        )
    session.commit()


def seed_sample_data(session: Session) -> None:
    for name, email, phone, city in SAMPLE_CUSTOMERS:
        session.add(Customer(name=name, email=email, phone=phone, city=city))
    for make, model, year, fuel, price in SAMPLE_VEHICLES:
        session.add(
            Vehicle(make=make, model=model, year=year, fuel_type=fuel, price=Decimal(price))
        )
    session.commit()


def init_database(db: Database, with_sample_data: bool) -> None:
    """Create tables; on an empty database add the users (and sample data if asked)."""
    db.create_all()
    with db.session_factory() as session:
        is_empty = session.scalar(select(User).limit(1)) is None
        seed_users(session)
        if is_empty and with_sample_data:
            seed_sample_data(session)


def reset_database(db: Database, with_sample_data: bool) -> None:
    """Drop everything and start again (used by the test-support API)."""
    Base.metadata.drop_all(db.engine)
    init_database(db, with_sample_data=with_sample_data)
