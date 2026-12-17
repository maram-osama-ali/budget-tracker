import json
from datetime import date, datetime, timedelta

from core.file_singleton import FileManager
from models.report import Report
from repositories.budget_limit_repository import BudgetLimitRepository
from repositories.category_repository import CategoryRepository

FILE = "reports"
ID = "report_id"


def in_period(value, start, end):
    return start <= value[:10] <= end


def months_between(start, end):
    months = []
    year = int(start[:4])
    month = int(start[5:7])
    while f"{year}-{month:02d}" <= end[:7]:
        months.append(f"{year}-{month:02d}-01")
        month += 1
        if month == 13:
            month = 1
            year += 1
    return months


class ReportRepository:
    def __init__(self):
        self.files = FileManager()

    def get_by_user(self, user_id):
        reports = []
        for row in self.files.read_all(FILE):
            report = Report(**row)
            if report.user_id == user_id:
                reports.append(report)
        reports.sort(key=lambda report: report.generated_at, reverse=True)
        return reports

    def get_by_id(self, report_id, user_id):
        row = self.files.find_by_id(FILE, ID, report_id)
        if row is None:
            return None
        report = Report(**row)
        if report.user_id != user_id:
            return None
        return report

    def add(self, user_id, start, end, summary):
        return self.files.insert(FILE, ID, {
            "user_id": user_id,
            "period_start": start,
            "period_end": end,
            "format": "SCREEN",
            "summary_data": json.dumps(summary),
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        })

    def mark_exported(self, report_id, file_format):
        return self.files.update(FILE, ID, report_id, {"format": file_format.upper()})

    def expenses(self, user_id, start, end):
        rows = []
        for row in self.files.read_all("expenses"):
            if row.get("user_id") != str(user_id):
                continue
            if row.get("is_deleted") == "1":
                continue
            if in_period(row.get("expense_date", ""), start, end):
                rows.append(row)
        return rows

    def total_income(self, user_id, start, end):
        total = 0
        for row in self.files.read_all("incomes"):
            if row.get("user_id") == str(user_id) and in_period(row.get("income_date", ""), start, end):
                total += float(row.get("amount") or 0)
        return round(total, 2)

    def build_summary(self, user_id, start, end):
        names = {}
        for category in CategoryRepository().get_for_user(user_id):
            names[category.category_id] = category.name

        expenses = self.expenses(user_id, start, end)
        total_expenses = round(sum(float(row.get("amount") or 0) for row in expenses), 2)
        total_income = self.total_income(user_id, start, end)

        by_category = {}
        for row in expenses:
            name = names.get(int(row["category_id"]), "Other") if row.get("category_id") else "Other"
            by_category[name] = by_category.get(name, 0) + float(row.get("amount") or 0)

        categories = []
        for name, amount in sorted(by_category.items(), key=lambda item: item[1], reverse=True):
            percent = round(amount / total_expenses * 100) if total_expenses else 0
            categories.append({"name": name, "amount": round(amount, 2), "percent": percent})

        top = sorted(expenses, key=lambda row: float(row.get("amount") or 0), reverse=True)[:5]
        top_expenses = []
        for row in top:
            top_expenses.append({
                "title": row.get("title", ""),
                "date": row.get("expense_date", ""),
                "category": names.get(int(row["category_id"]), "Other") if row.get("category_id") else "Other",
                "amount": round(float(row.get("amount") or 0), 2),
            })

        budgets = []
        budget_repo = BudgetLimitRepository()
        for month in months_between(start, end):
            for item in budget_repo.progress(user_id, month):
                budgets.append({
                    "month": month[:7],
                    "name": item["name"],
                    "limit": item["limit"].limit_amount,
                    "spent": item["spent"],
                    "percent": item["percent"],
                })

        start_date = date.fromisoformat(start)
        end_date = date.fromisoformat(end)
        days = (end_date - start_date).days + 1
        previous_end = start_date - timedelta(days=1)
        previous_start = previous_end - timedelta(days=days - 1)
        previous_income = self.total_income(user_id, previous_start.isoformat(), previous_end.isoformat())
        previous_rows = self.expenses(user_id, previous_start.isoformat(), previous_end.isoformat())
        previous_expenses = round(sum(float(row.get("amount") or 0) for row in previous_rows), 2)

        return {
            "total_income": total_income,
            "total_expenses": total_expenses,
            "net_savings": round(total_income - total_expenses, 2),
            "categories": categories,
            "top_expenses": top_expenses,
            "budgets": budgets,
            "previous": {
                "start": previous_start.isoformat(),
                "end": previous_end.isoformat(),
                "total_income": previous_income,
                "total_expenses": previous_expenses,
                "expense_change": round(total_expenses - previous_expenses, 2),
            },
        }
