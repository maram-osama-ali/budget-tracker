
from decimal import Decimal

from models.balance_calculator import BalanceCalculator


def test_net_balances():
    calculator = BalanceCalculator()

    memberships = [
        {"membership_id": "1", "group_id": "10"},
        {"membership_id": "2", "group_id": "10"},
        {"membership_id": "3", "group_id": "10"},
    ]

    bills = [
        {
            "bill_id": "1",
            "group_id": "10",
            "paid_by": "1",
            "total_amount": "300",
            "is_deleted": "0",
        }
    ]

    shares = [
        {"bill_id": "1", "member_id": "1", "amount_owed": "100"},
        {"bill_id": "1", "member_id": "2", "amount_owed": "100"},
        {"bill_id": "1", "member_id": "3", "amount_owed": "100"},
    ]

    balances = calculator.net_balances(
        "10", bills, shares, memberships
    )

    assert balances == {
        "1": Decimal("200.00"),
        "2": Decimal("-100.00"),
        "3": Decimal("-100.00"),
    }


def test_balances_sum_to_zero():
    calculator = BalanceCalculator()

    memberships = [
        {"membership_id": "1", "group_id": "10"},
        {"membership_id": "2", "group_id": "10"},
    ]

    bills = [
        {
            "bill_id": "1",
            "group_id": "10",
            "paid_by": "1",
            "total_amount": "200",
            "is_deleted": "0",
        }
    ]

    shares = [
        {"bill_id": "1", "member_id": "1", "amount_owed": "100"},
        {"bill_id": "1", "member_id": "2", "amount_owed": "100"},
    ]

    balances = calculator.net_balances(
        "10", bills, shares, memberships
    )

    assert sum(balances.values()) == Decimal("0.00")


def test_simplify_debts():
    calculator = BalanceCalculator()

    balances = {
        "1": Decimal("200.00"),
        "2": Decimal("-100.00"),
        "3": Decimal("-100.00"),
    }

    transfers = calculator.simplify_debts(balances)

    assert len(transfers) == 2
    assert sum(
        transfer["amount"] for transfer in transfers
    ) == Decimal("200.00")


def test_simplify_debts_correct_members():
    calculator = BalanceCalculator()

    balances = {
        "1": Decimal("200.00"),
        "2": Decimal("-100.00"),
        "3": Decimal("-100.00"),
    }

    transfers = calculator.simplify_debts(balances)

    assert len(transfers) == 2

    expected = [
        {
            "from": "2",
            "to": "1",
            "amount": Decimal("100.00")
        },
        {
            "from": "3",
            "to": "1",
            "amount": Decimal("100.00")
        }
    ]

    assert transfers == expected


def test_simplify_debts_zero_balances():
    calculator = BalanceCalculator()

    balances = {
        "1": Decimal("0.00"),
        "2": Decimal("0.00"),
        "3": Decimal("0.00"),
    }

    transfers = calculator.simplify_debts(balances)

    assert transfers == []


def test_simplify_debts_invalid_total():
    calculator = BalanceCalculator()

    balances = {
        "1": Decimal("200.00"),
        "2": Decimal("-100.00"),
    }

    try:
        calculator.simplify_debts(balances)
        assert False, "Expected ValueError"
    except ValueError:
        assert True


def test_confirmed_settlement_updates_balances():
    calculator = BalanceCalculator()

    memberships = [
        {"membership_id": "1", "group_id": "10"},
        {"membership_id": "2", "group_id": "10"},
    ]

    bills = [
        {
            "bill_id": "1",
            "group_id": "10",
            "paid_by": "1",
            "total_amount": "200",
            "is_deleted": "0",
        }
    ]

    shares = [
        {"bill_id": "1", "member_id": "1", "amount_owed": "100"},
        {"bill_id": "1", "member_id": "2", "amount_owed": "100"},
    ]

    settlements = [
        {
            "group_id": "10",
            "payer_id": "2",
            "payee_id": "1",
            "amount": "50",
            "status": "confirmed",
        }
    ]

    balances = calculator.net_balances(
        "10", bills, shares, memberships, settlements
    )

    assert balances == {
        "1": Decimal("50.00"),
        "2": Decimal("-50.00"),
    }
