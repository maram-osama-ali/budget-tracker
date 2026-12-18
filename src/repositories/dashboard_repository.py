from datetime import date
from repositories.repository_factory import RepositoryFactory


class DashboardRepository:
    def _month_expenses(self, user_id, year, month):
        repo = RepositoryFactory.get_repository("expense")
        return [e for e in repo.get_by_user(user_id)
                if e.expense_date[:7] == f"{year:04d}-{month:02d}"]

    def _month_incomes(self, user_id, year, month):
        repo = RepositoryFactory.get_repository("income")
        return [i for i in repo.get_by_user(user_id)
                if i.income_date[:7] == f"{year:04d}-{month:02d}"]

    def totals(self, user_id, year=None, month=None):
        today = date.today()
        year = year or today.year
        month = month or today.month
        expenses = self._month_expenses(user_id, year, month)
        incomes = self._month_incomes(user_id, year, month)
        total_expenses = sum(e.amount for e in expenses)
        total_income = sum(i.amount for i in incomes)
        return {
            "income": total_income,
            "expenses": total_expenses,
            "balance": total_income - total_expenses,
        }

    def spending_by_category(self, user_id, year=None, month=None):
        today = date.today()
        year = year or today.year
        month = month or today.month
        cat_repo = RepositoryFactory.get_repository("category")
        categories = {c.category_id: c for c in cat_repo.get_for_user(user_id)}
        totals = {}
        for e in self._month_expenses(user_id, year, month):
            totals[e.category_id] = totals.get(e.category_id, 0) + e.amount
        result = []
        for cat_id, amount in totals.items():
            cat = categories.get(cat_id)
            result.append({
                "name": cat.name if cat else "Other",
                "color": cat.color if cat else "#999999",
                "amount": amount,
            })
        result.sort(key=lambda r: r["amount"], reverse=True)
        return result

    def monthly_trend(self, user_id, months=6):
        today = date.today()
        trend = []
        y, m = today.year, today.month
        for _ in range(months):
            totals = self.totals(user_id, y, m)
            trend.append({"year": y, "month": m, **totals})
            m -= 1
            if m == 0:
                m = 12
                y -= 1
        return list(reversed(trend))

    def recent_transactions(self, user_id, limit=5):
        repo = RepositoryFactory.get_repository("expense")
        return repo.get_by_user(user_id)[:limit]

    def budget_vs_actual(self, user_id, year=None, month=None):
        totals = self.totals(user_id, year, month)
        return {
            "budget": totals["income"],
            "actual": totals["expenses"],
            "remaining": totals["income"] - totals["expenses"],
        }

    def group_summary(self, user_id):
        return []

    def refresh_alerts(self, user_id):
        data = self.budget_vs_actual(user_id)
        return data["remaining"] < 0
