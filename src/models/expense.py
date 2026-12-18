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
        receipt_path="",
    ):
        self.id = int(expense_id)
        self.user_id = int(user_id)
        self.category_id = int(category_id) if category_id not in (None, "") else None
        self.title = title
        self.amount = float(amount)
        self.expense_date = expense_date
        self.payment_method = payment_method
        self.note = note or ""
        self.rule_id = rule_id or None
        self.share_id = share_id or None
        self.is_deleted = str(is_deleted) in ("1", "True", "true")
        self.deleted_at = deleted_at or None
        self.created_at = created_at
        self.updated_at = updated_at
        self.receipt_path = receipt_path or None

    @property
    def is_from_shared_bill(self):
        """FR-05/FR-06: these can only be changed or deleted through the bill."""
        return bool(self.share_id)

    @property
    def is_from_recurring_rule(self):
        """FR-05: these CAN be edited individually, just not through the rule."""
        return bool(self.rule_id)
