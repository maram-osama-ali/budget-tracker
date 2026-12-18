import json
from datetime import date, datetime, timedelta

from core.file_singleton import FileManager
from models.report import Report
from repositories.budget_limit_repository import BudgetLimitRepository
from repositories.category_repository import CategoryRepository

FILE = "reports"
ID = "report_id"


def get_amount(item):
    return item["amount"]


def next_month(month):
    year = int(month[:4])
    number = int(month[5:7])
    if number == 12:
        return f"{year + 1}-01"
    return f"{year}-{number + 1:02d}"


class ReportRepository:
    def __init__(self):
        self.files = FileManager()

    def get_by_user(self, user_id):
        reports = []
        for row in self.files.read_all(FILE):
            report = Report(**row)
            if report.user_id == user_id:
                reports.append(report)
        reports.reverse()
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

    def get_expenses(self, user_id, start, end):
        expenses = []
        for row in self.files.read_all("expenses"):
            if row["user_id"] != str(user_id):
                continue
            if row["is_deleted"] == "1":
                continue
            if start <= row["expense_date"] <= end:
                expenses.append(row)
        return expenses

    def get_total(self, expenses):
        total = 0
        for row in expenses:
            total += float(row["amount"])
        return round(total, 2)

    def get_total_income(self, user_id, start, end):
        total = 0
        for row in self.files.read_all("incomes"):
            if row["user_id"] == str(user_id) and start <= row["income_date"] <= end:
                total += float(row["amount"])
        return round(total, 2)

    def get_category_names(self, user_id):
        names = {}
        for category in CategoryRepository().get_for_user(user_id):
            names[str(category.category_id)] = category.name
        return names

    def get_categories(self, expenses, names, total):
        amounts = {}
        for row in expenses:
            name = names.get(row["category_id"], "Other")
            if name not in amounts:
                amounts[name] = 0
            amounts[name] += float(row["amount"])

        categories = []
        for name in amounts:
            percent = 0
            if total > 0:
                percent = round(amounts[name] / total * 100)
            categories.append({"name": name, "amount": round(amounts[name], 2), "percent": percent})
        categories.sort(key=get_amount, reverse=True)
        return categories

    def get_top_expenses(self, expenses, names):
        items = []
        for row in expenses:
            items.append({
                "title": row["title"],
                "date": row["expense_date"],
                "category": names.get(row["category_id"], "Other"),
                "amount": round(float(row["amount"]), 2),
            })
        items.sort(key=get_amount, reverse=True)
        return items[:5]

    def get_budgets(self, user_id, start, end):
        budgets = []
        budget_repo = BudgetLimitRepository()
        month = start[:7]
        while month <= end[:7]:
            for item in budget_repo.progress(user_id, month + "-01"):
                budgets.append({
                    "month": month,
                    "name": item["name"],
                    "limit": item["limit"].limit_amount,
                    "spent": item["spent"],
                    "percent": item["percent"],
                })
            month = next_month(month)
        return budgets

    def get_previous(self, user_id, start, end, total_expenses):
        start_date = date.fromisoformat(start)
        end_date = date.fromisoformat(end)
        days = (end_date - start_date).days + 1
        previous_start = (start_date - timedelta(days=days)).isoformat()
        previous_end = (start_date - timedelta(days=1)).isoformat()

        previous_expenses = self.get_total(self.get_expenses(user_id, previous_start, previous_end))
        return {
            "start": previous_start,
            "end": previous_end,
            "total_income": self.get_total_income(user_id, previous_start, previous_end),
            "total_expenses": previous_expenses,
            "expense_change": round(total_expenses - previous_expenses, 2),
        }

    def get_group_balances(self, user_id):
        try:
            from models.balance_calculator import BalanceCalculator
        except ImportError:
            return []

        groups = {}
        for row in self.files.read_all("groups"):
            if row.get("status") != "deleted":
                groups[row["group_id"]] = row["name"]

        shared_bills = self.files.read_all("shared_bills")
        bill_shares = self.files.read_all("bill_shares")
        memberships = self.files.read_all("memberships")
        settlements = self.files.read_all("settlements")
        calculator = BalanceCalculator()

        balances = []
        for membership in memberships:
            if membership["user_id"] != str(user_id):
                continue
            if membership["group_id"] not in groups:
                continue
            try:
                group_balances = calculator.net_balances(membership["group_id"], shared_bills, bill_shares, memberships, settlements)
            except (ValueError, KeyError):
                continue
            amount = group_balances.get(str(membership["membership_id"]), 0)
            balances.append({"group": groups[membership["group_id"]], "balance": round(float(amount), 2)})
        return balances

    def build_summary(self, user_id, start, end):
        names = self.get_category_names(user_id)
        expenses = self.get_expenses(user_id, start, end)
        total_income = self.get_total_income(user_id, start, end)
        total_expenses = self.get_total(expenses)

        return {
            "total_income": total_income,
            "total_expenses": total_expenses,
            "net_savings": round(total_income - total_expenses, 2),
            "categories": self.get_categories(expenses, names, total_expenses),
            "top_expenses": self.get_top_expenses(expenses, names),
            "budgets": self.get_budgets(user_id, start, end),
            "previous": self.get_previous(user_id, start, end, total_expenses),
            "group_balances": self.get_group_balances(user_id),
        }