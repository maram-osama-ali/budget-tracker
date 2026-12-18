from unittest.mock import patch
from repositories.expense_repository import ExpenseRepository


@patch("repositories.expense_repository.FileManager")
def test_add_stores_receipt_path(mock_fm):
    mock_fm.return_value.insert.return_value = 99
    repo = ExpenseRepository()
    new_id = repo.add(
        user_id=1, category_id=1, title="Lunch", amount=50,
        expense_date="2026-01-01", payment_method="cash",
        receipt_path="uploads/receipts/abc.jpg",
    )
    row = mock_fm.return_value.insert.call_args[0][2]
    assert row["receipt_path"] == "uploads/receipts/abc.jpg"
    assert new_id == 99
