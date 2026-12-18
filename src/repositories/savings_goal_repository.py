from datetime import datetime

from core.file_singleton import FileManager
from models.savings_goal import SavingsGoal

FILE = "savings_goals"
ID = "goal_id"


class SavingsGoalRepository:
    def __init__(self):
        self.files = FileManager()

    def get_by_user(self, user_id):
        goals = []
        for row in self.files.read_all(FILE):
            goal = SavingsGoal(**row)
            if goal.user_id == user_id:
                goals.append(goal)
        return goals

    def get_by_id(self, goal_id, user_id):
        row = self.files.find_by_id(FILE, ID, goal_id)
        if row is None:
            return None
        goal = SavingsGoal(**row)
        if goal.user_id != user_id:
            return None
        return goal

    def add(self, user_id, name, target_amount, target_date):
        return self.files.insert(FILE, ID, {
            "user_id": user_id,
            "name": name.strip(),
            "target_amount": f"{float(target_amount):.2f}",
            "saved_amount": "0.00",
            "target_date": target_date,
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        })

    def update(self, goal_id, name, target_amount, target_date):
        changes = {
            "name": name.strip(),
            "target_amount": f"{float(target_amount):.2f}",
            "target_date": target_date,
        }
        return self.files.update(FILE, ID, goal_id, changes)

    def add_money(self, goal_id, user_id, amount):
        goal = self.get_by_id(goal_id, user_id)
        if goal is None:
            return False
        saved = goal.saved_amount + float(amount)
        return self.files.update(FILE, ID, goal_id, {"saved_amount": f"{saved:.2f}"})

    def delete(self, goal_id):
        return self.files.delete(FILE, ID, goal_id)
