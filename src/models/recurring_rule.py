from datetime import date, timedelta
import calendar

FREQUENCIES = ["weekly", "monthly", "yearly"]
STATUSES = ["active", "paused", "stopped"]


class RecurringRule:
    def __init__(self, rule_id, user_id, category_id, title, amount,
                 payment_method, frequency, start_date, next_date,
                 note="", end_date="", status="active",
                 created_at="", updated_at=""):
        self.id = int(rule_id)
        self.user_id = int(user_id)
        self.category_id = int(category_id)
        self.title = title
        self.amount = float(amount)
        self.payment_method = payment_method
        self.note = note
        self.frequency = frequency
        self.start_date = start_date
        self.next_date = next_date
        self.end_date = end_date or None
        self.status = status
        self.created_at = created_at
        self.updated_at = updated_at

    def to_dict(self):
        return {
            "rule_id": self.id,
            "user_id": self.user_id,
            "category_id": self.category_id,
            "title": self.title,
            "amount": self.amount,
            "payment_method": self.payment_method,
            "note": self.note,
            "frequency": self.frequency,
            "start_date": self.start_date,
            "next_date": self.next_date,
            "end_date": self.end_date or "",
            "status": self.status,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @staticmethod
    def validate(title, amount, category_id, frequency, start_date, end_date):
        errors = []
        if not title.strip():
            errors.append("Title is required.")
        try:
            if float(amount) <= 0:
                errors.append("Amount must be greater than zero.")
        except ValueError:
            errors.append("Amount must be a number.")
        if not category_id:
            errors.append("Category is required.")
        if frequency not in FREQUENCIES:
            errors.append("Choose a valid frequency.")
        start = None
        try:
            start = date.fromisoformat(start_date)
        except ValueError:
            errors.append("Enter a valid start date.")
        if end_date:
            try:
                end = date.fromisoformat(end_date)
                if start and end < start:
                    errors.append("End date must be after start date.")
            except ValueError:
                errors.append("Enter a valid end date.")
        return errors

    @staticmethod
    def next_occurrence(current, frequency):
        y, m, d = current.year, current.month, current.day
        if frequency == "weekly":
            return current + timedelta(days=7)
        if frequency == "monthly":
            m += 1
            if m > 12:
                m = 1
                y += 1
            last = calendar.monthrange(y, m)[1]
            return date(y, m, min(d, last))
        if frequency == "yearly":
            try:
                return date(y + 1, m, d)
            except ValueError:
                return date(y + 1, m, 28)
        return current
