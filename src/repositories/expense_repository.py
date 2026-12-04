"""Repository Pattern: all expenses.csv access goes through here.

Controllers must never touch FileManager or the CSV directly — same rule
as Lab 8. FR-06 asks for a 10-second undo window, so delete is a soft
delete (is_deleted flag) instead of removing the row.
"""
from datetime import datetime

from core.file_singleton import FileManager
from models.expense import Expense

ENTITY = "expenses"
ID_FIELD = "expense_id"
UNDO_WINDOW_SECONDS = 10

TIMESTAMP_FORMAT = "%Y-%m-%d %H:%M:%S"


def _now():
    return datetime.now().strftime(TIMESTAMP_FORMAT)


class ExpenseRepository:
    def __init__(self):
        self.file = FileManager()

    # ---------- read ----------
    def get_by_user(self, user_id, include_deleted=False):
        """Active expenses for one user, newest first."""
        rows = self.file.read_all(ENTITY)
        expenses = [
            Expense(**row)
            for row in rows
            if row["user_id"] == str(user_id)
            and (include_deleted or row["is_deleted"] != "1")
        ]
        expenses.sort(key=lambda e: e.expense_date, reverse=True)
        return expenses

    def get_by_id(self, expense_id):
        row = self.file.find_by_id(ENTITY, ID_FIELD, expense_id)
        return Expense(**row) if row else None

    def get_recently_deleted(self, user_id):
        """Soft-deleted expenses still inside the FR-06 10-second undo window."""
        return [
            e for e in self.get_by_user(user_id, include_deleted=True)
            if e.is_deleted and self.can_undo(e)
        ]

    # ---------- write ----------
    def add(self, user_id, category_id, title, amount, expense_date,
            payment_method, note=""):
        """FR-04. Returns the new expense_id."""
        now = _now()
        row = {
            "user_id": user_id,
            "category_id": category_id,
            "title": title,
            "amount": amount,
            "expense_date": expense_date,
            "payment_method": payment_method,
            "note": note,
            "rule_id": "",
            "share_id": "",
            "is_deleted": "0",
            "deleted_at": "",
            "created_at": now,
            "updated_at": now,
        }
        # TODO: once the budget module exists, trigger its recalculation here.
        return self.file.insert(ENTITY, ID_FIELD, row)

    def update(self, expense_id, changes):
        """FR-05. `changes` is a dict of the fields being edited."""
        changes = dict(changes)
        changes["updated_at"] = _now()
        # TODO: once the budget module exists, trigger its recalculation here.
        return self.file.update(ENTITY, ID_FIELD, expense_id, changes)

    def soft_delete(self, expense_id):
        """FR-06. Row stays in the file, marked deleted, until the undo window passes."""
        return self.file.update(ENTITY, ID_FIELD, expense_id, {
            "is_deleted": "1",
            "deleted_at": _now(),
        })

    def undo_delete(self, expense_id):
        return self.file.update(ENTITY, ID_FIELD, expense_id, {
            "is_deleted": "0",
            "deleted_at": "",
        })

    def can_undo(self, expense):
        if not expense.is_deleted or not expense.deleted_at:
            return False
        deleted_at = datetime.strptime(expense.deleted_at, TIMESTAMP_FORMAT)
        return (datetime.now() - deleted_at).total_seconds() <= UNDO_WINDOW_SECONDS
