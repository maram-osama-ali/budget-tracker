from core.file_singleton import FileManager

EXPENSES_FILE = "expenses"
INCOMES_FILE = "incomes"


class SearchRepository:
    def __init__(self):
        self.files = FileManager()

    def search(self, user_id, keyword):
        keyword = keyword.strip().lower()
        results = []

        for row in self.files.read_all(EXPENSES_FILE):
            if int(row["user_id"]) != user_id:
                continue
            if row.get("is_deleted") == "1":
                continue
            text = (row.get("title", "") + " " + row.get("note", "")).lower()
            if keyword in text:
                results.append({
                    "type": "Expense",
                    "title": row.get("title", ""),
                    "note": row.get("note", ""),
                    "amount": row.get("amount", ""),
                    "date": row.get("expense_date", ""),
                })

        for row in self.files.read_all(INCOMES_FILE):
            if int(row["user_id"]) != user_id:
                continue
            text = (row.get("source", "") + " " + row.get("note", "")).lower()
            if keyword in text:
                results.append({
                    "type": "Income",
                    "title": row.get("source", "").capitalize(),
                    "note": row.get("note", ""),
                    "amount": row.get("amount", ""),
                    "date": row.get("income_date", ""),
                })

        results.sort(key=lambda r: r["date"], reverse=True)
        return results