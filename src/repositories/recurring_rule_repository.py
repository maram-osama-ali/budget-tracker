from datetime import date, datetime

from core.file_singleton import FileManager
from models.recurring_rule import RecurringRule

ENTITY = "recurring_rules"
ID_FIELD = "rule_id"


def _now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


class RecurringRuleRepository:
    def __init__(self):
        self.file = FileManager()

    def get_by_user(self, user_id, include_stopped=True):
        rows = self.file.read_all(ENTITY)
        rules = [RecurringRule(**r) for r in rows if r["user_id"] == str(user_id)]
        if not include_stopped:
            rules = [r for r in rules if r.status != "stopped"]
        rules.sort(key=lambda r: r.next_date)
        return rules

    def get_by_id(self, rule_id):
        row = self.file.find_by_id(ENTITY, ID_FIELD, rule_id)
        return RecurringRule(**row) if row else None

    def add(self, user_id, category_id, title, amount, payment_method,
            frequency, start_date, note="", end_date=""):
        now = _now()
        row = {
            "user_id": user_id,
            "category_id": category_id,
            "title": title,
            "amount": amount,
            "payment_method": payment_method,
            "note": note,
            "frequency": frequency,
            "start_date": start_date,
            "next_date": start_date,
            "end_date": end_date,
            "status": "active",
            "created_at": now,
            "updated_at": now,
        }
        return self.file.insert(ENTITY, ID_FIELD, row)

    def update(self, rule_id, changes):
        changes = dict(changes)
        changes["updated_at"] = _now()
        return self.file.update(ENTITY, ID_FIELD, rule_id, changes)

    def set_status(self, rule_id, status):
        return self.file.update(ENTITY, ID_FIELD, rule_id, {
            "status": status,
            "updated_at": _now(),
        })

    def generate_due(self, user_id):
        from repositories.expense_repository import ExpenseRepository
        expense_repo = ExpenseRepository()
        today = date.today()
        created = 0
        for rule in self.get_by_user(user_id, include_stopped=False):
            if rule.status != "active":
                continue
            next_date = date.fromisoformat(rule.next_date)
            end = date.fromisoformat(rule.end_date) if rule.end_date else None
            guard = 0
            while next_date <= today and guard < 60:
                if end and next_date > end:
                    self.set_status(rule.id, "stopped")
                    break
                expense_repo.add(
                    user_id=rule.user_id,
                    category_id=rule.category_id,
                    title=rule.title,
                    amount=rule.amount,
                    expense_date=next_date.isoformat(),
                    payment_method=rule.payment_method,
                    note=rule.note,
                    rule_id=rule.id,
                )
                created += 1
                next_date = RecurringRule.next_occurrence(next_date, rule.frequency)
                guard += 1
            self.update(rule.id, {"next_date": next_date.isoformat()})
        return created
