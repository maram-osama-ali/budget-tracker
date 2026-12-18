from datetime import date, datetime


class SavingsGoal:
    def __init__(self, goal_id, user_id, name, target_amount, saved_amount, target_date, created_at):
        self.goal_id = int(goal_id)
        self.user_id = int(user_id)
        self.name = name
        self.target_amount = round(float(target_amount), 2)
        self.saved_amount = round(float(saved_amount or 0), 2)
        self.target_date = target_date
        self.created_at = created_at

    def to_dict(self):
        return {
            "goal_id": self.goal_id,
            "user_id": self.user_id,
            "name": self.name,
            "target_amount": f"{self.target_amount:.2f}",
            "saved_amount": f"{self.saved_amount:.2f}",
            "target_date": self.target_date,
            "created_at": self.created_at,
        }

    def percent(self):
        return round(self.saved_amount / self.target_amount * 100)

    def remaining(self):
        return max(round(self.target_amount - self.saved_amount, 2), 0)

    def is_completed(self):
        return self.saved_amount >= self.target_amount

    @staticmethod
    def validate(name, target_amount, target_date):
        errors = []

        if name.strip() == "":
            errors.append("Name is required.")
        elif len(name) > 60:
            errors.append("Name can be at most 60 characters.")

        try:
            if float(target_amount) <= 0:
                errors.append("Target must be greater than zero.")
        except ValueError:
            errors.append("Target must be a number.")

        if target_date != "":
            try:
                if datetime.strptime(target_date, "%Y-%m-%d").date() < date.today():
                    errors.append("Target date cannot be in the past.")
            except ValueError:
                errors.append("Choose a valid target date.")

        return errors

    @staticmethod
    def validate_amount(amount):
        try:
            if float(amount) <= 0:
                return ["Amount must be greater than zero."]
        except ValueError:
            return ["Amount must be a number."]
        return []
