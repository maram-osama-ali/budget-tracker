"""Expense model — Member 2 (FR-04 Add, FR-05 Edit, FR-06 Delete).

One Expense = one row of data/expenses.csv. Field names below match the
CSV header exactly, so ExpenseRepository can build an Expense with
Expense(**row) straight from csv.DictReader, same as Lab 8's User model.
"""


class Expense:
    def __init__(
        self,
        expense_id,
        user_id,
        category_id,
        title,
        amount,
        expense_date,
        payment_method,
        note="",
        rule_id="",
        share_id="",
        is_deleted="0",
        deleted_at="",
        created_at="",
        updated_at="",
    ):
        self.id = int(expense_id)
        self.user_id = int(user_id)
        self.category_id = int(category_id) if category_id not in (None, "") else None
        self.title = title
        self.amount = float(amount)
        self.expense_date = expense_date          # "YYYY-MM-DD"
        self.payment_method = payment_method
        self.note = note or ""
        self.rule_id = rule_id or None             # set -> created by a recurring rule
        self.share_id = share_id or None           # set -> created by a shared bill
        self.is_deleted = str(is_deleted) in ("1", "True", "true")
        self.deleted_at = deleted_at or None        # "YYYY-MM-DD HH:MM:SS"
        self.created_at = created_at
        self.updated_at = updated_at

    @property
    def is_from_shared_bill(self):
        """FR-05/FR-06: these can only be changed or deleted through the bill."""
        return bool(self.share_id)

    @property
    def is_from_recurring_rule(self):
        """FR-05: these CAN be edited individually, just not through the rule."""
        return bool(self.rule_id)
