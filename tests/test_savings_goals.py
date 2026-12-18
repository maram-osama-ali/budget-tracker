import pytest

import config
from models.savings_goal import SavingsGoal
from repositories.savings_goal_repository import SavingsGoalRepository


@pytest.fixture
def data_dir(tmp_path, monkeypatch):
    content = "goal_id,user_id,name,target_amount,saved_amount,target_date,created_at\n1,1,Laptop,1000.00,0.00,,\n"
    (tmp_path / "savings_goals.csv").write_text(content, encoding="utf-8")
    monkeypatch.setattr(config, "DATA_DIR", str(tmp_path))
    return tmp_path


def test_savings_goal_rejects_zero_target_and_past_date():
    errors = SavingsGoal.validate("Laptop", "0", "2020-01-01")
    assert "Target must be greater than zero." in errors
    assert "Target date cannot be in the past." in errors


def test_adding_money_updates_progress_and_completes_goal(data_dir):
    repo = SavingsGoalRepository()

    repo.add_money(1, 1, "400")
    goal = repo.get_by_id(1, 1)
    assert goal.saved_amount == 400.00
    assert goal.percent() == 40
    assert goal.is_completed() is False

    repo.add_money(1, 1, "600")
    assert repo.get_by_id(1, 1).is_completed() is True
    assert repo.add_money(1, 2, "50") is False
