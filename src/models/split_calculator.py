"""FR-18 / NFR-3: split a bill between members without losing a cent.

Strategy pattern (bonus 1D): every split method is its own class with the same
two methods, ``check`` and ``compute``. ``SplitCalculator`` only picks the right
strategy, so a new method (for example "by income") is added by writing one more
class and calling ``register`` -- nothing else changes.

All money is handled as whole cents (``int``) and ``Decimal``, never ``float``,
so rounding errors cannot appear. The cents left over by a division are handed
out by ``fix_rounding`` (largest remainder first), so the parts always add up
to the bill exactly.
"""
from abc import ABC, abstractmethod
from decimal import Decimal, InvalidOperation

CENT = Decimal("0.01")
MAX_TOTAL = Decimal("9999999999.99")      # DECIMAL(12,2) in the design document
MAX_MEMBERS = 20                          # FR-07: a group has at most 20 members


class SplitError(ValueError):
    """Raised when a split is invalid. Nothing is saved when this happens."""


# --------------------------------------------------------------------------
# Parsing helpers
# --------------------------------------------------------------------------
def parse_decimal(value, label):
    """Turn user input into a finite Decimal or raise SplitError."""
    if isinstance(value, Decimal):
        number = value
    else:
        text = str(value if value is not None else "").strip().replace(",", ".")
        if text == "":
            raise SplitError(f"{label} is required.")
        try:
            number = Decimal(text)
        except InvalidOperation:
            raise SplitError(f"{label} must be a number.")
    if not number.is_finite():
        raise SplitError(f"{label} must be a number.")
    if abs(number) > Decimal("1e12"):
        raise SplitError(f"{label} is too large.")
    return number


def parse_money(value, label="Amount"):
    """A money value with at most two decimals, returned as a Decimal."""
    number = parse_decimal(value, label)
    if abs(number) > MAX_TOTAL:
        raise SplitError(f"{label} is too large.")
    if number != number.quantize(CENT):
        raise SplitError(f"{label} can have at most two decimal places.")
    return number.quantize(CENT)


def parse_ratio(value, label):
    """A percentage or number of shares: at most four decimals (DECIMAL(12,4))."""
    number = parse_decimal(value, label)
    if number != number.quantize(Decimal("0.0001")):
        raise SplitError(f"{label} can have at most four decimal places.")
    return number


def to_cents(amount):
    return int((amount * 100).to_integral_value())


def from_cents(cents):
    return (Decimal(cents) / 100).quantize(CENT)


def fix_rounding(total_cents, exact_cents):
    """Round fractional cent amounts so that they add up to ``total_cents``.

    ``exact_cents`` holds the exact (fractional) amount of each part in cents.
    Every part is rounded down, then the cents that are missing are given one by
    one to the parts with the biggest fractional remainder (the first part wins
    a tie). Returns a list of whole cents whose sum is exactly ``total_cents``.
    """
    floors = [int(part // 1) for part in exact_cents]
    missing = total_cents - sum(floors)
    if missing < 0 or missing > len(floors):
        raise SplitError("The parts do not add up to the bill total.")
    order = sorted(
        range(len(floors)),
        key=lambda i: (-(exact_cents[i] - floors[i]), i),
    )
    for index in order[:missing]:
        floors[index] += 1
    return floors


# --------------------------------------------------------------------------
# Strategies (one class per split method)
# --------------------------------------------------------------------------
class SplitStrategy(ABC):
    """One way of dividing a bill. Subclasses set ``method`` and ``label``."""

    method = ""
    label = ""
    needs_values = True          # False for the equal split

    @abstractmethod
    def check(self, raw_values, count):
        """Validate the raw inputs and return them as a list of Decimals."""

    @abstractmethod
    def compute(self, total_cents, values):
        """Return the amount in whole cents for each participant."""


class EqualSplit(SplitStrategy):
    method = "equal"
    label = "Equally"
    needs_values = False

    def check(self, raw_values, count):
        return [None] * count

    def compute(self, total_cents, values):
        count = len(values)
        exact = [Decimal(total_cents) / count] * count
        return fix_rounding(total_cents, exact)


class ExactSplit(SplitStrategy):
    method = "exact"
    label = "Exact amounts"

    def check(self, raw_values, count):
        values = _values_for(raw_values, count, "Amount")
        parsed = [parse_money(v, "Amount") for v in values]
        if any(v < 0 for v in parsed):
            raise SplitError("Amounts cannot be negative.")
        return parsed

    def compute(self, total_cents, values):
        cents = [to_cents(v) for v in values]
        if sum(cents) != total_cents:
            raise SplitError(
                f"The amounts add up to {from_cents(sum(cents))} "
                f"but the bill total is {from_cents(total_cents)}."
            )
        return cents


class PercentageSplit(SplitStrategy):
    method = "percentage"
    label = "Percentages"

    def check(self, raw_values, count):
        values = _values_for(raw_values, count, "Percentage")
        parsed = [parse_ratio(v, "Percentage") for v in values]
        if any(v < 0 or v > 100 for v in parsed):
            raise SplitError("Each percentage must be between 0 and 100.")
        return parsed

    def compute(self, total_cents, values):
        if sum(values) != 100:
            raise SplitError(
                f"The percentages add up to {sum(values).normalize():f}, not 100."
            )
        exact = [Decimal(total_cents) * v / 100 for v in values]
        return fix_rounding(total_cents, exact)


class SharesSplit(SplitStrategy):
    method = "shares"
    label = "Shares"

    def check(self, raw_values, count):
        values = _values_for(raw_values, count, "Shares")
        parsed = [parse_ratio(v, "Shares") for v in values]
        if any(v <= 0 for v in parsed):
            raise SplitError("Each participant needs more than zero shares.")
        return parsed

    def compute(self, total_cents, values):
        whole = sum(values)
        exact = [Decimal(total_cents) * v / whole for v in values]
        return fix_rounding(total_cents, exact)


def _values_for(raw_values, count, label):
    if raw_values is None or len(raw_values) != count:
        raise SplitError(f"{label} is required for every participant.")
    return list(raw_values)


# --------------------------------------------------------------------------
# Context
# --------------------------------------------------------------------------
class SplitCalculator:
    """Picks the strategy for a split method and runs it."""

    def __init__(self, strategies=None):
        self._strategies = {}
        for strategy in strategies or (
            EqualSplit(), ExactSplit(), PercentageSplit(), SharesSplit()
        ):
            self.register(strategy)

    def register(self, strategy):
        """Add a new split method without changing any existing code."""
        self._strategies[strategy.method] = strategy

    @property
    def methods(self):
        return list(self._strategies)

    def labels(self):
        return {m: s.label for m, s in self._strategies.items()}

    def split(self, method, total, member_ids, values=None):
        """Divide ``total`` between ``member_ids``.

        ``values`` holds one input per participant (an amount, a percentage or a
        number of shares) and is ignored for an equal split. Returns a list of
        dicts: ``{"member_id", "share_value", "amount_owed"}`` where
        ``amount_owed`` is a Decimal with two decimals and all of them add up to
        ``total`` exactly. Raises ``SplitError`` for any invalid input.
        """
        strategy = self._strategies.get(method)
        if strategy is None:
            raise SplitError("Choose a valid split method.")

        total = parse_money(total, "Total")
        if total <= 0:
            raise SplitError("Total must be greater than zero.")
        if total > MAX_TOTAL:
            raise SplitError("Total is too large.")

        member_ids = list(member_ids or [])
        if not member_ids:
            raise SplitError("Choose at least one participant.")
        if len(member_ids) != len(set(member_ids)):
            raise SplitError("A participant can only be chosen once.")
        if len(member_ids) > MAX_MEMBERS:
            raise SplitError(f"A bill has at most {MAX_MEMBERS} participants.")

        parsed = strategy.check(values, len(member_ids))
        cents = strategy.compute(to_cents(total), parsed)

        # Last safety net (NFR-3): never return parts that do not add up.
        if sum(cents) != to_cents(total) or any(c < 0 for c in cents):
            raise SplitError("The parts do not add up to the bill total.")

        return [
            {
                "member_id": member_id,
                "share_value": value,
                "amount_owed": from_cents(part),
            }
            for member_id, value, part in zip(member_ids, parsed, cents)
        ]

    # Named shortcuts, one per split method of FR-18.
    def equal(self, total, member_ids):
        return self.split("equal", total, member_ids)

    def exact(self, total, member_ids, amounts):
        return self.split("exact", total, member_ids, amounts)

    def percentage(self, total, member_ids, percentages):
        return self.split("percentage", total, member_ids, percentages)

    def shares(self, total, member_ids, shares):
        return self.split("shares", total, member_ids, shares)

    fix_rounding = staticmethod(fix_rounding)
