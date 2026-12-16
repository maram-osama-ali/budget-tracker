from core.file_singleton import FileManager
from models.budget_limit import BudgetLimit
from repositories.category_repository import CategoryRepository
from repositories.notification_repository import NotificationRepository

FILE = "budget_limits"
ID = "limit_id"
EXPENSES_FILE = "expenses"


def previous_month(month):
    year = int(month[:4])
    number = int(month[5:7])
    if number == 1:
        return f"{year - 1}-12-01"
    return f"{year}-{number - 1:02d}-01"


class BudgetLimitRepository:
    def __init__(self):
        self.files = FileManager()

    def get_for_month(self, user_id, month):
        limits = []
        for row in self.files.read_all(FILE):
            limit = BudgetLimit(**row)
            if limit.user_id == user_id and limit.month == month:
                limits.append(limit)
        limits.sort(key=lambda limit: limit.category_id is not None)
        return limits

    def get_by_id(self, limit_id, user_id):
        row = self.files.find_by_id(FILE, ID, limit_id)
        if row is None:
            return None
        limit = BudgetLimit(**row)
        if limit.user_id != user_id:
            return None
        return limit

    def exists(self, user_id, category_id, month, ignore_id=None):
        for limit in self.get_for_month(user_id, month):
            if limit.limit_id != ignore_id and limit.category_id == category_id:
                return True
        return False

    def add(self, user_id, category_id, month, limit_amount, alert_threshold):
        return self.files.insert(FILE, ID, {
            "user_id": user_id,
            "category_id": category_id if category_id else "",
            "month": month,
            "limit_amount": f"{float(limit_amount):.2f}",
            "alert_threshold": int(alert_threshold),
            "warn_alert_sent": "0",
            "full_alert_sent": "0",
        })

    def update(self, limit_id, limit_amount, alert_threshold):
        changes = {
            "limit_amount": f"{float(limit_amount):.2f}",
            "alert_threshold": int(alert_threshold),
        }
        return self.files.update(FILE, ID, limit_id, changes)

    def set_alerts(self, limit_id, warn_sent, full_sent):
        changes = {
            "warn_alert_sent": "1" if warn_sent else "0",
            "full_alert_sent": "1" if full_sent else "0",
        }
        return self.files.update(FILE, ID, limit_id, changes)

    def delete(self, limit_id):
        return self.files.delete(FILE, ID, limit_id)

    def spent(self, user_id, category_id, month):
        total = 0
        for row in self.files.read_all(EXPENSES_FILE):
            if row.get("user_id") != str(user_id):
                continue
            if row.get("is_deleted") == "1":
                continue
            if not row.get("expense_date", "").startswith(month[:7]):
                continue
            if category_id is not None and row.get("category_id") != str(category_id):
                continue
            total += float(row.get("amount") or 0)
        return round(total, 2)

    def progress(self, user_id, month):
        names = {}
        for category in CategoryRepository().get_for_user(user_id):
            names[category.category_id] = category.name

        rows = []
        for limit in self.get_for_month(user_id, month):
            spent = self.spent(user_id, limit.category_id, month)
            percent = round(spent / limit.limit_amount * 100)
            if limit.category_id is None:
                name = "Overall"
            else:
                name = names.get(limit.category_id, "Deleted category")
            rows.append({
                "limit": limit,
                "name": name,
                "spent": spent,
                "percent": percent,
                "left": round(limit.limit_amount - spent, 2),
            })
        return rows

    def refresh_alerts(self, user_id, month):
        notifications = NotificationRepository()

        for row in self.progress(user_id, month):
            limit = row["limit"]
            percent = row["percent"]
            warn_sent = limit.warn_alert_sent
            full_sent = limit.full_alert_sent

            if percent >= limit.alert_threshold and not warn_sent:
                message = f"You have used {percent}% of your {row['name']} budget for {month[:7]}."
                notifications.create(user_id, "budget_alert", message, "budget_limit", limit.limit_id)
                warn_sent = True
            if percent < limit.alert_threshold:
                warn_sent = False

            if percent >= 100 and not full_sent:
                message = f"You have reached your {row['name']} budget for {month[:7]}."
                notifications.create(user_id, "budget_alert", message, "budget_limit", limit.limit_id)
                full_sent = True
            if percent < 100:
                full_sent = False

            if warn_sent != limit.warn_alert_sent or full_sent != limit.full_alert_sent:
                self.set_alerts(limit.limit_id, warn_sent, full_sent)

    def copy_from_previous(self, user_id, month):
        copied = 0
        for limit in self.get_for_month(user_id, previous_month(month)):
            if not self.exists(user_id, limit.category_id, month):
                self.add(user_id, limit.category_id, month, limit.limit_amount, limit.alert_threshold)
                copied += 1
        return copied
