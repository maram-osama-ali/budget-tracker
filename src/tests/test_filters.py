from unittest.mock import patch
from repositories.expense_repository import ExpenseRepository

ROWS = [
    {"expense_id": "1", "user_id": "1", "category_id": "1", "title": "A",
     "amount": "10", "expense_date": "2026-01-01", "payment_method": "cash",
     "note": "", "rule_id": "", "share_id": "", "is_deleted": "0",
     "deleted_at": "", "created_at": "", "updated_at": ""},
    {"expense_id": "2", "user_id": "1", "category_id": "1", "title": "B",
     "amount": "50", "expense_date": "2026-01-02", "payment_method": "cash",
     "note": "", "rule_id": "", "share_id": "", "is_deleted": "0",
     "deleted_at": "", "created_at": "", "updated_at": ""},
]


@patch("repositories.expense_repository.FileManager")
def test_filter_by_min_amount(mock_fm):
    mock_fm.return_value.read_all.return_value = ROWS
    repo = ExpenseRepository()
    result = repo.filter("1", min_amount="20")
    assert len(result) == 1
    assert result[0].title == "B"
