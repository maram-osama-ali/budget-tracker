"""NFR-3 Data integrity: invalid money is rejected and never saved, every split
adds up to its bill, and the net balances of a group always add up to 0.00.

The SRS asks for 15-20 unit tests of validation and split rules plus 100
concurrent shared-bill creations. This file holds them (Member 3).
"""
import random
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

import pytest

from _bill_fixtures import bill_env  # noqa: F401
from models.bill_service import BillService
from models.split_calculator import (
    EqualSplit, SplitCalculator, SplitError, SplitStrategy, fix_rounding,
)

calculator = SplitCalculator()


# --------------------------------------------------------------------------
# 1. Invalid totals and invalid split inputs are rejected (parametrized: 19 cases)
# --------------------------------------------------------------------------
@pytest.mark.parametrize("total", [
    "0", "0.00", "-5", "-0.01", "abc", "", "   ", "NaN", "inf", "1e309",
    "10.005", "10000000000",
])
def test_invalid_totals_are_rejected(total):
    with pytest.raises(SplitError):
        calculator.equal(total, [1, 2])


@pytest.mark.parametrize("method, values", [
    ("exact", ["60", "30"]),            # adds up to 90, not 100
    ("exact", ["110", "-10"]),          # negative amount
    ("percentage", ["50", "49.99"]),    # not 100
    ("percentage", ["120", "-20"]),     # out of range
    ("shares", ["0", "1"]),             # zero shares
    ("shares", ["-1", "3"]),            # negative shares
    ("exact", ["ten", "90"]),           # not a number
    ("exact", ["100.001", "0"]),        # more than two decimals
    ("percentage", None),               # values missing
])
def test_invalid_split_values_are_rejected(method, values):
    with pytest.raises(SplitError):
        calculator.split(method, "100.00", [1, 2], values)


def test_invalid_participants_are_rejected():
    with pytest.raises(SplitError):
        calculator.equal("10.00", [])                  # nobody
    with pytest.raises(SplitError):
        calculator.equal("10.00", [1, 1])              # same person twice
    with pytest.raises(SplitError):
        calculator.equal("10.00", list(range(21)))     # more than 20
    with pytest.raises(SplitError):
        calculator.split("by_height", "10.00", [1, 2])  # unknown method


# --------------------------------------------------------------------------
# 2. Every split adds up to its bill exactly (500 random cases, all methods)
# --------------------------------------------------------------------------
def test_every_split_sums_exactly_to_the_total():
    rng = random.Random(203)
    for _ in range(500):
        total = Decimal(rng.randint(1, 5_000_000)) / 100
        count = rng.randint(1, 20)
        members = list(range(count))
        method = rng.choice(["equal", "exact", "percentage", "shares"])

        if method == "equal":
            values = None
        elif method == "shares":
            values = [str(rng.randint(1, 9)) for _ in members]
        elif method == "percentage":
            cuts = sorted(rng.randint(0, 10_000) for _ in range(count - 1))
            points = [0] + cuts + [10_000]
            values = [str(Decimal(b - a) / 100) for a, b in zip(points, points[1:])]
        else:
            first = [Decimal(rng.randint(0, int(total * 100))) / 100 for _ in range(count - 1)]
            first.sort()
            points = [Decimal(0)] + first + [total]
            values = [str(b - a) for a, b in zip(points, points[1:])]

        parts = calculator.split(method, total, members, values)
        owed = [p["amount_owed"] for p in parts]
        assert sum(owed) == total, (method, total, values)
        assert all(a >= 0 for a in owed)


def test_fix_rounding_hands_out_the_missing_cents_by_largest_remainder():
    exact = [Decimal("3333.3333"), Decimal("3333.3333"), Decimal("3333.3334")]   # in cents
    assert fix_rounding(10000, exact) == [3333, 3333, 3334]


def test_strategy_pattern_allows_a_new_split_method_without_changing_the_calculator():
    class FirstPaysAll(SplitStrategy):
        method = "first_pays_all"
        label = "First pays all"
        needs_values = False

        def check(self, raw_values, count):
            return [None] * count

        def compute(self, total_cents, values):
            return [total_cents] + [0] * (len(values) - 1)

    custom = SplitCalculator()
    custom.register(FirstPaysAll())
    parts = custom.split("first_pays_all", "9.99", [7, 8, 9])
    assert [p["amount_owed"] for p in parts] == [Decimal("9.99"), Decimal("0.00"), Decimal("0.00")]
    assert "first_pays_all" not in SplitCalculator().methods
    assert isinstance(EqualSplit(), SplitStrategy)


# --------------------------------------------------------------------------
# 3. An invalid bill saves nothing
# --------------------------------------------------------------------------
def _row_counts(env):
    counts = {}
    for name in ("shared_bills", "bill_shares", "expenses", "notifications"):
        text = (env.data_dir / f"{name}.csv").read_text(encoding="utf-8")
        counts[name] = len(text.strip().splitlines())
    return counts


def _bill_args(env, **overrides):
    args = dict(group_id=env.group_id, recorded_by=env.user_ids[0], title="Dinner",
                total="90.00", bill_date="2026-11-05", category_id=1,
                paid_by=env.member_ids[0], split_method="equal",
                participants=env.member_ids, values=None, note="")
    args.update(overrides)
    return args


@pytest.mark.parametrize("overrides", [
    {"total": "0"},
    {"total": "-10"},
    {"total": "abc"},
    {"title": "   "},
    {"bill_date": "2999-01-01"},                       # future date
    {"bill_date": "not-a-date"},
    {"split_method": "percentage", "values": ["50", "40", "5"]},
    {"split_method": "exact", "values": ["30", "30", "20"]},
    {"participants": []},
    {"category_id": 999},                              # unknown category
])
def test_invalid_bill_saves_nothing(bill_env, overrides):
    before = _row_counts(bill_env)
    with pytest.raises(ValueError):
        BillService().record_bill(**_bill_args(bill_env, **overrides))
    assert _row_counts(bill_env) == before


def test_payer_and_participants_must_belong_to_the_group(bill_env):
    before = _row_counts(bill_env)
    with pytest.raises(ValueError, match="payer"):
        BillService().record_bill(**_bill_args(bill_env, paid_by=999))
    with pytest.raises(ValueError, match="participant"):
        BillService().record_bill(**_bill_args(bill_env, participants=[bill_env.member_ids[0], 999]))
    assert _row_counts(bill_env) == before


def test_a_failure_half_way_is_rolled_back(bill_env, monkeypatch):
    service = BillService()
    calls = {"n": 0}
    real_add = service.expenses.add

    def failing_add(*args, **kwargs):
        calls["n"] += 1
        if calls["n"] == 2:
            raise RuntimeError("disk full")
        return real_add(*args, **kwargs)

    monkeypatch.setattr(service.expenses, "add", failing_add)
    with pytest.raises(RuntimeError):
        service.record_bill(**_bill_args(bill_env))

    assert service.bills.get_by_group(bill_env.group_id) == []
    assert service.shares.get_by_bill(1) == []
    assert service.net_balances(bill_env.group_id) == {}
    # the one personal expense that was already written is hidden again
    assert all(e.is_deleted for uid in bill_env.user_ids
               for e in service.expenses.get_by_user(uid, include_deleted=True)
               if e.share_id)


# --------------------------------------------------------------------------
# 4. Balances: the net balances of a group add up to 0.00
# --------------------------------------------------------------------------
def test_net_balances_add_up_to_zero_after_record_edit_and_delete(bill_env):
    service = BillService()
    a, b, c = bill_env.member_ids

    bill_1 = service.record_bill(**_bill_args(bill_env, total="100.00"))
    service.record_bill(**_bill_args(bill_env, total="250.50", paid_by=b,
                                     split_method="shares", values=["1", "2", "3"]))
    assert sum(service.net_balances(bill_env.group_id).values()) == Decimal("0.00")

    service.update_bill(bill_1, bill_env.group_id, bill_env.user_ids[0],
                        title="Dinner", total="100.00", bill_date="2026-11-05",
                        category_id=1, paid_by=c, split_method="percentage",
                        participants=[a, b], values=["70", "30"])
    balances = service.net_balances(bill_env.group_id)
    assert sum(balances.values()) == Decimal("0.00")

    service.delete_bill(bill_1, bill_env.group_id)
    assert sum(service.net_balances(bill_env.group_id).values()) == Decimal("0.00")


# --------------------------------------------------------------------------
# 5. 100 concurrent shared-bill creations (the SRS success criterion)
# --------------------------------------------------------------------------
def test_100_concurrent_bills_keep_every_split_and_the_group_balanced(bill_env):
    members = bill_env.member_ids
    methods = ["equal", "exact", "percentage", "shares"]

    def create(i):
        method = methods[i % 4]
        total = Decimal(1000 + i * 7) / 100 + Decimal("0.01")      # odd cents on purpose
        if method == "equal":
            values = None
        elif method == "exact":
            first = (total / 3).quantize(Decimal("0.01"))
            values = [str(first), str(first), str(total - 2 * first)]
        elif method == "percentage":
            values = ["33.33", "33.33", "33.34"]
        else:
            values = ["1", "2", "3"]
        return BillService().record_bill(
            group_id=bill_env.group_id, recorded_by=bill_env.user_ids[0],
            title=f"Bill {i}", total=str(total), bill_date="2026-11-05",
            category_id=1, paid_by=members[i % 3], split_method=method,
            participants=members, values=values)

    with ThreadPoolExecutor(max_workers=20) as pool:
        bill_ids = list(pool.map(create, range(100)))

    service = BillService()
    assert len(bill_ids) == len(set(bill_ids)) == 100              # no id used twice

    bills = service.bills.get_by_group(bill_env.group_id)
    assert len(bills) == 100
    for bill in bills:
        shares = service.shares.get_by_bill(bill.bill_id)
        assert len(shares) == 3
        assert sum(s.amount_owed for s in shares) == bill.total_amount

    all_shares = [s for b in bills for s in service.shares.get_by_bill(b.bill_id)]
    assert len({s.share_id for s in all_shares}) == 300             # no share id twice

    generated = [e for uid in bill_env.user_ids
                 for e in service.expenses.get_by_user(uid) if e.share_id]
    assert len(generated) == 300                                    # one expense per share
    assert len({e.share_id for e in generated}) == 300

    assert sum(service.net_balances(bill_env.group_id).values()) == Decimal("0.00")
