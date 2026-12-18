import pytest

import config
from models.budget_limit import BudgetLimit
from repositories.budget_limit_repository import BudgetLimitRepository

FILES = {
    "categories": "category_id,user_id,name,color,is_default\n1,,Food,#E76F51,1\n",
    "expenses": "expense_id,user_id,category_id,title,amount,expense_date,payment_method,note,rule_id,share_id,is_deleted,deleted_at,created_at,updated_at\n"
                "1,1,1,Groceries,850.00,2026-11-02,card,,,,0,,,\n",
    "budget_limits": "limit_id,user_id,category_id,month,limit_amount,alert_threshold,warn_alert_sent,full_alert_sent\n"
                     "1,1,1,2026-11-01,1000.00,80,0,0\n",
    "notifications": "notification_id,user_id,type,message,ref_type,ref_id,is_read,created_at\n",
    "notification_preferences": "preference_id,user_id,type,is_enabled\n",
}


@pytest.fixture
def data_dir(tmp_path, monkeypatch):
    for name, content in FILES.items():
        (tmp_path / f"{name}.csv").write_text(content, encoding="utf-8")
    monkeypatch.setattr(config, "DATA_DIR", str(tmp_path))
    return tmp_path


def test_budget_limit_rejects_zero_amount():
    errors = BudgetLimit.validate("0", "80", "2026-11")
    assert "Limit must be greater than zero." in errors


def test_budget_alert_is_sent_once_when_threshold_is_reached(data_dir):
    repo = BudgetLimitRepository()

    repo.refresh_alerts(1, "2026-11-01")
    repo.refresh_alerts(1, "2026-11-01")

    lines = (data_dir / "notifications.csv").read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 2
    assert "85% of your Food budget" in lines[1]
    assert repo.get_by_id(1, 1).warn_alert_sent is True
