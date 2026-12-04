from datetime import datetime

from core.file_singleton import FileManager
from models.income import Income

FILE = "incomes"
ID = "income_id"


class IncomeRepository:
    def __init__(self):
        self.files = FileManager()

    def get_by_user(self, user_id):
        incomes = []
        for row in self.files.read_all(FILE):
            if int(row["user_id"]) == user_id:
                incomes.append(Income(**row))
        incomes.sort(key=lambda income: income.income_date, reverse=True)
        return incomes

    def get_by_id(self, income_id, user_id):
        row = self.files.find_by_id(FILE, ID, income_id)
        if row is None or int(row["user_id"]) != user_id:
            return None
        return Income(**row)

    def add(self, user_id, source, amount, income_date, note):
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        rows = self.files.read_all(FILE)
        new_id = self.files.next_id(FILE, ID)
        rows.append({
            "income_id": new_id,
            "user_id": user_id,
            "source": source,
            "amount": f"{float(amount):.2f}",
            "income_date": income_date,
            "note": note,
            "created_at": now,
            "updated_at": now,
        })
        self.files.write_all(FILE, rows)
        return new_id

    def update(self, income_id, source, amount, income_date, note):
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        changes = {
            "source": source,
            "amount": f"{float(amount):.2f}",
            "income_date": income_date,
            "note": note,
            "updated_at": now,
        }
        return self.files.update(FILE, ID, income_id, changes)

    def delete(self, income_id):
        return self.files.delete(FILE, ID, income_id)