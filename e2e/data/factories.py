"""Test-data builders (Faker). Every value is unique per call so tests never collide.

Usage:
    customer = customer_data()                    # random valid customer
    customer = customer_data(city="Ghent")        # override any field
"""

import random
from datetime import date
from typing import Any
from uuid import uuid4

from faker import Faker

fake = Faker("en_US")

FUEL_TYPES = ("Petrol", "Diesel", "Hybrid", "Electric")
MAKES_MODELS = {
    "Audi": ["A3", "A4", "Q4 e-tron"],
    "Ford": ["Puma", "Focus", "Kuga"],
    "Kia": ["Niro", "Ceed", "EV6"],
    "Opel": ["Corsa", "Astra", "Mokka"],
    "Peugeot": ["208", "308", "3008"],
}


def unique_suffix() -> str:
    return uuid4().hex[:6]


def customer_data(**overrides: Any) -> dict[str, Any]:
    suffix = unique_suffix()
    # keep names simple (letters/spaces) so they are easy to search and assert on
    company = fake.last_name()
    data = {
        "name": f"{company} Fleet {suffix}",
        "email": f"{company.lower()}.{suffix}@example.test",
        "phone": "+32 " + fake.numerify("## ### ## ##"),
        "city": fake.city(),
    }
    data.update(overrides)
    return data


def vehicle_data(**overrides: Any) -> dict[str, Any]:
    make = random.choice(list(MAKES_MODELS))
    data = {
        "make": make,
        "model": f"{random.choice(MAKES_MODELS[make])} {unique_suffix()}",
        "year": date.today().year,
        "fuel_type": random.choice(FUEL_TYPES),
        "price": f"{random.randrange(18_000, 65_000, 50)}.00",
    }
    data.update(overrides)
    return data
