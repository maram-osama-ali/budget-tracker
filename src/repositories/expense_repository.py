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

    def get_by_user(self, user_id, include_deleted=False):
        rows = self.file.read_all(ENTITY)
        expenses = [
            Expense(**row) for row in rows
            if row["user_id"] == str(user_id)
            and (include_deleted or row["is_deleted"] != "1")
        ]
        expenses.sort(key=lambda e: e.expense_date, reverse=True)
        return expenses

    def get_by_id(self, expense_id):
        row = self.file.find_by_id(ENTITY, ID_FIELD, expense_id)
        return Expense(**row) if row else None

    def get_recently_deleted(self, user_id):
        return [
            e for e in self.get_by_user(user_id, include_deleted=True)
            if e.is_deleted and self.can_undo(e)
        ]

    def filter(self, user_id, start_date=None, end_date=None, category_id=None,
               min_amount=None, max_amount=None, sort="date_desc"):
        expenses = self.get_by_user(user_id)
        if start_date:
            expenses = [e for e in expenses if e.expense_date >= start_date]
        if end_date:
            expenses = [e for e in expenses if e.expense_date <= end_date]
        if category_id:
            expenses = [e for e in expenses if str(e.category_id) == str(category_id)]
        if min_amount:
            expenses = [e for e in expenses if e.amount >= float(min_amount)]
        if max_amount:
            expenses = [e for e in expenses if e.amount <= float(max_amount)]

        key_funcs = {
            "date_desc": (lambda e: e.expense_date, True),
            "date_asc": (lambda e: e.expense_date, False),
            "amount_desc": (lambda e: e.amount, True),
            "amount_asc": (lambda e: e.amount, False),
            "title_asc": (lambda e: e.title.lower(), False),
        }
        key, reverse = key_funcs.get(sort, key_funcs["date_desc"])
        expenses.sort(key=key, reverse=reverse)
        return expenses

    def add(self, user_id, category_id, title, amount, expense_date,
            payment_method, note="", rule_id="", share_id="", receipt_path=""):
        now = _now()
        row = {
            "user_id": user_id,
            "category_id": category_id,
            "title": title,
            "amount": amount,
            "expense_date": expense_date,
            "payment_method": payment_method,
            "note": note,
            "rule_id": rule_id,
            "share_id": share_id,
            "is_deleted": "0",
            "deleted_at": "",
            "created_at": now,
            "updated_at": now,
            "receipt_path": receipt_path,
        }
        return self.file.insert(ENTITY, ID_FIELD, row)

    def update(self, expense_id, changes):
        changes = dict(changes)
        changes["updated_at"] = _now()
        return self.file.update(ENTITY, ID_FIELD, expense_id, changes)

    def soft_delete(self, expense_id):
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
