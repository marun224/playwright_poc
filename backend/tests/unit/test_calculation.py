from decimal import Decimal

import pytest

from app.calculation import CalculationError, calculate, rv_percent


def test_plan_example_30000_36m_20000km() -> None:
    result = calculate(Decimal("30000"), 36, 20_000)

    assert result.rv_percent == Decimal(48)
    assert result.residual_value == Decimal("14400")
    assert result.as_dict()["depreciation"] == "433.33"
    assert result.as_dict()["interest"] == "92.50"
    assert result.as_dict()["service"] == "33.33"
    assert result.monthly_rental == Decimal("559.17")


@pytest.mark.parametrize(
    ("term", "km", "expected_rv"),
    [
        (24, 15_000, 60),
        (36, 15_000, 50),
        (48, 15_000, 40),
        (60, 15_000, 30),
        (36, 19_999, 50),  # below the first full 5,000 step
        (36, 20_000, 48),
        (36, 30_000, 44),
        (60, 60_000, 12),
        (24, 5_000, 60),  # low km never raises RV above base
    ],
)
def test_rv_percent(term: int, km: int, expected_rv: int) -> None:
    assert rv_percent(term, km) == Decimal(expected_rv)


def test_rv_percent_never_below_minimum() -> None:
    # 60 months base 30% - 9 steps x 2% = 12%; the floor of 10% is reached only by extrapolation
    assert rv_percent(60, 70_000) == Decimal(10)


@pytest.mark.parametrize(
    ("price", "term", "km", "expected"),
    [
        ("30000", 36, 20_000, "559.17"),
        # RV 60% -> 13140; 365.00 + 73.00 + 16.667 = 454.667
        ("21900", 24, 10_000, "454.67"),
        # RV 26% -> 12714; 603.10 + 128.3625 + 41.667 = 773.129
        ("48900", 60, 25_000, "773.13"),
    ],
)
def test_monthly_rental_values(price: str, term: int, km: int, expected: str) -> None:
    assert calculate(Decimal(price), term, km).monthly_rental == Decimal(expected)


@pytest.mark.parametrize(
    ("price", "term", "km", "message"),
    [
        ("0", 36, 20_000, "Price"),
        ("30000", 12, 20_000, "Term"),
        ("30000", 36, 4_999, "Km per year"),
        ("30000", 36, 60_001, "Km per year"),
    ],
)
def test_invalid_input_raises(price: str, term: int, km: int, message: str) -> None:
    with pytest.raises(CalculationError, match=message):
        calculate(Decimal(price), term, km)
