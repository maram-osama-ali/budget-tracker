from datetime import date
from models.recurring_rule import RecurringRule


def test_next_occurrence_monthly_clips_to_month_end():
    assert RecurringRule.next_occurrence(date(2026, 1, 31), "monthly") == date(2026, 2, 28)


def test_validate_rejects_bad_amount():
    errors = RecurringRule.validate("Rent", "-5", "1", "monthly", "2026-01-01", "")
    assert errors
