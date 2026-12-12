"""Database tables. Deliberately small: users, customers, vehicles, quotes, contracts."""

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Date, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base, Money

ROLE_ADMIN = "admin"
ROLE_VIEWER = "viewer"

FUEL_TYPES = ("Petrol", "Diesel", "Hybrid", "Electric")
TERMS = (24, 36, 48, 60)

QUOTE_OPEN = "Open"
QUOTE_CONVERTED = "Converted"
CONTRACT_ACTIVE = "Active"
CONTRACT_TERMINATED = "Terminated"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True)
    full_name: Mapped[str] = mapped_column(String(100))
    password_hash: Mapped[str] = mapped_column(String(200))
    role: Mapped[str] = mapped_column(String(20))

    @property
    def is_admin(self) -> bool:
        return self.role == ROLE_ADMIN


class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(120), unique=True)
    phone: Mapped[str] = mapped_column(String(30), default="")
    city: Mapped[str] = mapped_column(String(60), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class Vehicle(Base):
    __tablename__ = "vehicles"

    id: Mapped[int] = mapped_column(primary_key=True)
    make: Mapped[str] = mapped_column(String(50))
    model: Mapped[str] = mapped_column(String(50))
    year: Mapped[int] = mapped_column(Integer)
    fuel_type: Mapped[str] = mapped_column(String(20))
    price: Mapped[Decimal] = mapped_column(Money)

    @property
    def label(self) -> str:
        return f"{self.make} {self.model} ({self.year})"


class Quote(Base):
    __tablename__ = "quotes"

    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"))
    vehicle_id: Mapped[int] = mapped_column(ForeignKey("vehicles.id"))
    term_months: Mapped[int] = mapped_column(Integer)
    km_per_year: Mapped[int] = mapped_column(Integer)
    price: Mapped[Decimal] = mapped_column(Money)
    monthly_rental: Mapped[Decimal] = mapped_column(Money)
    status: Mapped[str] = mapped_column(String(20), default=QUOTE_OPEN)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    customer: Mapped[Customer] = relationship(lazy="joined")
    vehicle: Mapped[Vehicle] = relationship(lazy="joined")

    @property
    def number(self) -> str:
        return f"Q-{self.id:05d}"


class Contract(Base):
    __tablename__ = "contracts"

    id: Mapped[int] = mapped_column(primary_key=True)
    quote_id: Mapped[int] = mapped_column(ForeignKey("quotes.id"), unique=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"))
    vehicle_id: Mapped[int] = mapped_column(ForeignKey("vehicles.id"))
    term_months: Mapped[int] = mapped_column(Integer)
    km_per_year: Mapped[int] = mapped_column(Integer)
    monthly_rental: Mapped[Decimal] = mapped_column(Money)
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(20), default=CONTRACT_ACTIVE)
    terminated_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    termination_reason: Mapped[str] = mapped_column(String(200), default="")

    quote: Mapped[Quote] = relationship(lazy="joined")
    customer: Mapped[Customer] = relationship(lazy="joined")
    vehicle: Mapped[Vehicle] = relationship(lazy="joined")

    @property
    def number(self) -> str:
        return f"C-{self.id:05d}"
