"""FR-18: the split methods (Member 3, 3 required unit tests)."""
from decimal import Decimal

import pytest

from models.split_calculator import SplitCalculator, SplitError


def amounts(parts):
    return [part["amount_owed"] for part in parts]


def test_equal_split_gives_leftover_cent_to_first_member_and_loses_nothing():
    parts = SplitCalculator().equal("100.00", [1, 2, 3])

    assert amounts(parts) == [Decimal("33.34"), Decimal("33.33"), Decimal("33.33")]
    assert sum(amounts(parts)) == Decimal("100.00")


def test_percentages_must_add_up_to_exactly_100():
    calculator = SplitCalculator()

    with pytest.raises(SplitError, match="not 100"):
        calculator.percentage("100.00", [1, 2], ["50", "40"])

    parts = calculator.percentage("200.00", [1, 2], ["25", "75"])
    assert amounts(parts) == [Decimal("50.00"), Decimal("150.00")]


def test_exact_amounts_and_shares_always_add_up_to_the_total():
    calculator = SplitCalculator()

    with pytest.raises(SplitError, match="bill total"):
        calculator.exact("100.00", [1, 2], ["60.00", "30.00"])

    parts = calculator.shares("10.00", [1, 2], ["1", "2"])
    assert amounts(parts) == [Decimal("3.33"), Decimal("6.67")]
    assert sum(amounts(parts)) == Decimal("10.00")
