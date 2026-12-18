from datetime import datetime


class BudgetLimit:
    def __init__(self, limit_id, user_id, category_id, month, limit_amount, alert_threshold, warn_alert_sent, full_alert_sent):
        self.limit_id = int(limit_id)
        self.user_id = int(user_id)
        self.category_id = int(category_id) if category_id else None
        self.month = month
        self.limit_amount = round(float(limit_amount), 2)
        self.alert_threshold = int(alert_threshold)
        self.warn_alert_sent = warn_alert_sent == "1"
        self.full_alert_sent = full_alert_sent == "1"

    def to_dict(self):
        return {
            "limit_id": self.limit_id,
            "user_id": self.user_id,
            "category_id": self.category_id if self.category_id else "",
            "month": self.month[:7],
            "limit_amount": f"{self.limit_amount:.2f}",
            "alert_threshold": self.alert_threshold,
        }

    @staticmethod
    def validate(amount, threshold, month):
        errors = []

        try:
            if float(amount) <= 0:
                errors.append("Limit must be greater than zero.")
        except ValueError:
            errors.append("Limit must be a number.")

        try:
            threshold = int(threshold)
            if threshold < 1 or threshold > 99:
                errors.append("Alert percentage must be between 1 and 99.")
        except ValueError:
            errors.append("Alert percentage must be a whole number.")

        try:
            datetime.strptime(month, "%Y-%m")
        except ValueError:
            errors.append("Choose a valid month.")

        return errors
