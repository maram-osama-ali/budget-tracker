
from decimal import Decimal, InvalidOperation


class Settlement:
    """Represent a payment between two group members."""

    def __init__(
        self,
        settlement_id,
        group_id,
        payer_id,
        payee_id,
        amount,
        settlement_date,
        status="pending",
        note="",
        reject_reason="",
        created_at="",
        resolved_at="",
        reminder_sent_at=""
    ):
        self.settlement_id = settlement_id
        self.group_id = group_id
        self.payer_id = payer_id
        self.payee_id = payee_id
        self.amount = amount
        self.settlement_date = settlement_date
        self.status = status
        self.note = note
        self.reject_reason = reject_reason
        self.created_at = created_at
        self.resolved_at = resolved_at
        self.reminder_sent_at = reminder_sent_at

    def to_dict(self):
        """Convert the settlement object to a dictionary."""

        return {
            "settlement_id": self.settlement_id,
            "group_id": self.group_id,
            "payer_id": self.payer_id,
            "payee_id": self.payee_id,
            "amount": self.amount,
            "settlement_date": self.settlement_date,
            "status": self.status,
            "note": self.note,
            "reject_reason": self.reject_reason,
            "created_at": self.created_at,
            "resolved_at": self.resolved_at,
            "reminder_sent_at": self.reminder_sent_at
        }

    def validate(self):
        """Validate settlement data before saving."""

        if not self.group_id:
            raise ValueError("Group ID is required.")

        if not self.payer_id or not self.payee_id:
            raise ValueError("Both members are required.")

        if str(self.payer_id) == str(self.payee_id):
            raise ValueError("Members cannot settle with themselves.")

        try:
            amount = Decimal(str(self.amount))

            if not amount.is_finite() or amount <= 0:
                raise ValueError("Settlement amount must be positive.")

        except (InvalidOperation, TypeError):
            raise ValueError("Invalid settlement amount.")

        if self.status not in ("pending", "confirmed", "rejected"):
            raise ValueError("Invalid settlement status.")

        return True
