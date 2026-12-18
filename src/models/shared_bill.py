"""FR-09: a bill recorded in a group, and each participant's share of it."""
from datetime import date, datetime
from decimal import Decimal

from models.split_calculator import SplitCalculator, SplitError, parse_money

TITLE_MAX = 100
NOTE_MAX = 500
TRUE_VALUES = ("1", "True", "true")


class SharedBill:
    def __init__(self, bill_id, group_id, paid_by, category_id, title,
                 total_amount, bill_date, split_method, note="",
                 receipt_path="", is_deleted="0", created_at="", updated_at=""):
        self.bill_id = int(bill_id)
        self.group_id = int(group_id)
        self.paid_by = int(paid_by)                  # membership_id of the payer
        self.category_id = int(category_id) if category_id not in (None, "") else None
        self.title = title
        self.total_amount = Decimal(str(total_amount)).quantize(Decimal("0.01"))
        self.bill_date = bill_date
        self.split_method = split_method
        self.note = note or ""
        self.receipt_path = receipt_path or ""
        self.is_deleted = str(is_deleted) in TRUE_VALUES
        self.created_at = created_at
        self.updated_at = updated_at

    def to_dict(self):
        return {
            "bill_id": self.bill_id,
            "group_id": self.group_id,
            "paid_by": self.paid_by,
            "category_id": self.category_id if self.category_id else "",
            "title": self.title,
            "total_amount": f"{self.total_amount:.2f}",
            "bill_date": self.bill_date,
            "split_method": self.split_method,
            "note": self.note,
        }

    @staticmethod
    def validate(title, total, bill_date, category_id, paid_by,
                 split_method, note=""):
        """Return a list of error messages; an empty list means the bill is valid."""
        errors = []

        title = (title or "").strip()
        if not title:
            errors.append("Title is required.")
        elif len(title) > TITLE_MAX:
            errors.append(f"Title can have at most {TITLE_MAX} characters.")

        try:
            amount = parse_money(total, "Total")
            if amount <= 0:
                errors.append("Total must be greater than zero.")
        except SplitError as error:
            errors.append(str(error))

        try:
            parsed = datetime.strptime((bill_date or "").strip(), "%Y-%m-%d").date()
            if parsed > date.today():
                errors.append("The date cannot be in the future.")
        except ValueError:
            errors.append("Choose a valid date.")

        if str(category_id or "").strip() == "":
            errors.append("Choose a category.")
        if str(paid_by or "").strip() == "":
            errors.append("Choose who paid.")
        if split_method not in SplitCalculator().methods:
            errors.append("Choose a valid split method.")
        if len(note or "") > NOTE_MAX:
            errors.append(f"Note can have at most {NOTE_MAX} characters.")

        return errors


class BillShare:
    """One participant's part of a bill (``member_id`` is a membership id)."""

    def __init__(self, share_id, bill_id, member_id, share_value, amount_owed):
        self.share_id = int(share_id)
        self.bill_id = int(bill_id)
        self.member_id = int(member_id)
        self.share_value = share_value if share_value not in (None, "") else None
        self.amount_owed = Decimal(str(amount_owed)).quantize(Decimal("0.01"))

    def to_dict(self):
        return {
            "share_id": self.share_id,
            "bill_id": self.bill_id,
            "member_id": self.member_id,
            "share_value": self.share_value or "",
            "amount_owed": f"{self.amount_owed:.2f}",
        }
