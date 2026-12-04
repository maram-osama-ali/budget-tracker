from datetime import datetime

SOURCES = ["salary", "allowance", "freelance", "other"]


class Income:
    def __init__(self, income_id, user_id, source, amount, income_date,
                 note="", created_at="", updated_at=""):
        self.income_id = int(income_id)
        self.user_id = int(user_id)
        self.source = source
        self.amount = round(float(amount), 2)
        self.income_date = income_date
        self.note = note
        self.created_at = created_at
        self.updated_at = updated_at

    def to_dict(self):
        return {
            "income_id": self.income_id,
            "user_id": self.user_id,
            "source": self.source,
            "amount": f"{self.amount:.2f}",
            "income_date": self.income_date,
            "note": self.note,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @staticmethod
    def validate(source, amount, income_date, note):
        errors = []

        if source not in SOURCES:
            errors.append("Choose a valid source.")

        try:
            if float(amount) <= 0:
                errors.append("Amount must be greater than zero.")
        except ValueError:
            errors.append("Amount must be a number.")

        try:
            datetime.strptime(income_date, "%Y-%m-%d")
        except ValueError:
            errors.append("Enter a valid date.")

        if source == "other" and note == "":
            errors.append("Write the source of this income.")

        if len(note) > 500:
            errors.append("Note can be at most 500 characters.")

        return errors