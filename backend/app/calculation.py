"""Lease calculation (see docs/PLAN.md §1). Pure functions, exact Decimal arithmetic.

RV%        = base(term) - 2% for every full 5,000 km/year above 15,000   (min 10%)
Residual   = price x RV%
Depreciation / month = (price - residual) / term
Interest / month     = (price + residual) / 2 x 5% / 12
Service / month      = km_per_year x 0.02 / 12
Monthly rental       = sum, rounded half-up to 2 decimals (components summed unrounded)
"""

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

BASE_RV_PERCENT = {24: Decimal(60), 36: Decimal(50), 48: Decimal(40), 60: Decimal(30)}
MIN_RV_PERCENT = Decimal(10)
KM_THRESHOLD = 15_000
KM_STEP = 5_000
RV_DROP_PER_STEP = Decimal(2)
ANNUAL_INTEREST_RATE = Decimal("0.05")
SERVICE_RATE_PER_KM = Decimal("0.02")
MIN_KM, MAX_KM = 5_000, 60_000

CENT = Decimal("0.01")


class CalculationError(ValueError):
    """Raised for inputs outside the allowed range."""


@dataclass(frozen=True)
class LeaseResult:
    price: Decimal
    term_months: int
    km_per_year: int
    rv_percent: Decimal
    residual_value: Decimal
    depreciation: Decimal
    interest: Decimal
    service: Decimal
    monthly_rental: Decimal

    def as_dict(self) -> dict[str, str | int]:
        """JSON-friendly view: components shown rounded to cents, as strings."""
        return {
            "price": str(self.price.quantize(CENT)),
            "term_months": self.term_months,
            "km_per_year": self.km_per_year,
            "rv_percent": str(self.rv_percent),
            "residual_value": str(_round(self.residual_value)),
            "depreciation": str(_round(self.depreciation)),
            "interest": str(_round(self.interest)),
            "service": str(_round(self.service)),
            "monthly_rental": str(self.monthly_rental),
        }


def _round(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def rv_percent(term_months: int, km_per_year: int) -> Decimal:
    steps = max(0, (km_per_year - KM_THRESHOLD) // KM_STEP)
    return max(MIN_RV_PERCENT, BASE_RV_PERCENT[term_months] - RV_DROP_PER_STEP * steps)


def calculate(price: Decimal, term_months: int, km_per_year: int) -> LeaseResult:
    if price <= 0:
        raise CalculationError("Price must be greater than 0")
    if term_months not in BASE_RV_PERCENT:
        raise CalculationError("Term must be one of 24, 36, 48, 60 months")
    if not MIN_KM <= km_per_year <= MAX_KM:
        raise CalculationError(f"Km per year must be between {MIN_KM:,} and {MAX_KM:,}")

    rv = rv_percent(term_months, km_per_year)
    residual = price * rv / 100
    depreciation = (price - residual) / term_months
    interest = (price + residual) / 2 * ANNUAL_INTEREST_RATE / 12
    service = km_per_year * SERVICE_RATE_PER_KM / 12
    monthly = _round(depreciation + interest + service)
    return LeaseResult(
        price=price,
        term_months=term_months,
        km_per_year=km_per_year,
        rv_percent=rv,
        residual_value=residual,
        depreciation=depreciation,
        interest=interest,
        service=service,
        monthly_rental=monthly,
    )
