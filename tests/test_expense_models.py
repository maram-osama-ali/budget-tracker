from models.expense import Expense


def make_expense(**overrides):
    data = {
        "expense_id": "1",
        "user_id": "1",
        "category_id": "2",
        "title": "Lunch",
        "amount": "50.5",
        "expense_date": "2025-01-10",
        "payment_method": "cash",
    }
    data.update(overrides)
    return Expense(**data)


def test_expense_creation():
    e = make_expense()
    assert e.id == 1
    assert e.user_id == 1
    assert e.category_id == 2
    assert e.title == "Lunch"
    assert e.amount == 50.5
    assert e.payment_method == "cash"


def test_expense_defaults():
    e = make_expense()
    assert e.note == ""
    assert e.rule_id is None
    assert e.share_id is None
    assert e.is_deleted is False
    assert e.deleted_at is None


def test_expense_empty_category_is_none():
    e = make_expense(category_id="")
    assert e.category_id is None


def test_expense_is_deleted_flag():
    assert make_expense(is_deleted="1").is_deleted is True
    assert make_expense(is_deleted="0").is_deleted is False


def test_expense_from_shared_bill():
    assert make_expense(share_id="5").is_from_shared_bill is True
    assert make_expense().is_from_shared_bill is False


def test_expense_from_recurring_rule():
    assert make_expense(rule_id="3").is_from_recurring_rule is True
    assert make_expense().is_from_recurring_rule is False
