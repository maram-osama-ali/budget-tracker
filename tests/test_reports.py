import pytest

import config
from repositories.report_repository import ReportRepository

FILES = {
    "categories": "category_id,user_id,name,color,is_default\n1,,Food,#E76F51,1\n2,,Transport,#2A9D8F,1\n",
    "expenses": "expense_id,user_id,category_id,title,amount,expense_date,payment_method,note,rule_id,share_id,is_deleted,deleted_at,created_at,updated_at\n"
                "1,1,1,Groceries,300.00,2026-11-02,card,,,,0,,,\n"
                "2,1,2,Taxi,100.50,2026-11-10,cash,,,,0,,,\n"
                "3,1,1,Deleted dinner,999.00,2026-11-12,card,,,,1,,,\n"
                "4,1,1,October lunch,50.00,2026-10-20,cash,,,,0,,,\n"
                "5,2,1,Other user,700.00,2026-11-05,cash,,,,0,,,\n",
    "incomes": "income_id,user_id,source,amount,income_date,note,created_at,updated_at\n"
               "1,1,salary,1000.00,2026-11-01,,,\n"
               "2,1,salary,1000.00,2026-12-01,,,\n",
    "budget_limits": "limit_id,user_id,category_id,month,limit_amount,alert_threshold,warn_alert_sent,full_alert_sent\n",
    "reports": "report_id,user_id,period_start,period_end,format,summary_data,generated_at\n",
}


@pytest.fixture
def data_dir(tmp_path, monkeypatch):
    for name, content in FILES.items():
        (tmp_path / f"{name}.csv").write_text(content, encoding="utf-8")
    monkeypatch.setattr(config, "DATA_DIR", str(tmp_path))
    return tmp_path


def test_report_summary_totals(data_dir):
    summary = ReportRepository().build_summary(1, "2026-11-01", "2026-11-30")

    assert summary["total_income"] == 1000.00
    assert summary["total_expenses"] == 400.50
    assert summary["net_savings"] == 599.50
    assert summary["categories"][0] == {"name": "Food", "amount": 300.00, "percent": 75}
    assert summary["previous"]["total_expenses"] == 50.00
