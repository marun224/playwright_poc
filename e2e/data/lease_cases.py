"""Hand-calculated lease cases (independent of the app code) for data-driven tests.

Formula (docs/PLAN.md §1):
    RV% = base(term) - 2% per full 5,000 km above 15,000;  base 24:60 36:50 48:40 60:30
    depreciation = (price - residual) / term
    interest     = (price + residual) / 2 x 5% / 12
    service      = km x 0.02 / 12
    monthly      = sum (unrounded), rounded half-up to cents
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class LeaseCase:
    id: str
    vehicle: str  # start of the vehicle option text (seeded vehicles)
    price: str
    term_months: int
    km_per_year: int
    rv_percent: str
    residual: str
    depreciation: str
    interest: str
    service: str
    monthly: str


LEASE_CASES = [
    # the example from the plan
    LeaseCase("golf-36m-20k", "Volkswagen Golf", "30000.00", 36, 20_000,
              "48", "14400.00", "433.33", "92.50", "33.33", "559.17"),
    # short term, low km -> RV at base 60%
    LeaseCase("clio-24m-10k", "Renault Clio", "21900.00", 24, 10_000,
              "60", "13140.00", "365.00", "73.00", "16.67", "454.67"),
    # long term, two km steps -> RV 26%
    LeaseCase("bmw-60m-25k", "BMW 320d", "48900.00", 60, 25_000,
              "26", "12714.00", "603.10", "128.36", "41.67", "773.13"),
    # exactly at the km threshold -> no RV reduction
    LeaseCase("tesla-48m-15k", "Tesla Model 3", "42990.00", 48, 15_000,
              "40", "17196.00", "537.38", "125.39", "25.00", "687.76"),
    # total is exactly x.xx5 -> rounds half-up
    LeaseCase("corolla-36m-40k", "Toyota Corolla", "32500.00", 36, 40_000,
              "40", "13000.00", "541.67", "94.79", "66.67", "703.13"),
]  # fmt: skip


def euro(amount: str) -> str:
    """Format like the app: 14400.00 -> €14,400.00"""
    return f"€{float(amount):,.2f}"
