import shutil

import pytest

import app as app_module
import config


def make_app():
    if hasattr(app_module, "create_app"):
        return app_module.create_app()
    return app_module.app


@pytest.fixture
def client(tmp_path, monkeypatch):
    shutil.copytree(config.SEED_DIR, tmp_path / "data")
    monkeypatch.setattr(config, "DATA_DIR", str(tmp_path / "data"))
    flask_app = make_app()
    flask_app.config["TESTING"] = True
    test_client = flask_app.test_client()
    with test_client.session_transaction() as session:
        session["user_id"] = "1"
    return test_client


def test_logged_out_user_is_sent_to_login(tmp_path, monkeypatch):
    shutil.copytree(config.SEED_DIR, tmp_path / "data")
    monkeypatch.setattr(config, "DATA_DIR", str(tmp_path / "data"))
    test_client = make_app().test_client()

    for url in ["/income/", "/categories/", "/search/?q=uber", "/budgets/", "/reports/"]:
        response = test_client.get(url)
        assert response.status_code == 302
        assert "login" in response.headers["Location"]


def test_income_add_edit_and_delete(client):
    response = client.post("/income/add", data={"source": "freelance", "amount": "250", "income_date": "2026-11-25", "note": "Poster"}, follow_redirects=True)
    assert "Income added." in response.text
    assert "Poster" in client.get("/income/").text

    response = client.post("/income/add", data={"source": "salary", "amount": "-5", "income_date": "2026-11-25", "note": ""}, follow_redirects=True)
    assert "Income added." not in response.text

    response = client.post("/income/3/edit", data={"source": "freelance", "amount": "300", "income_date": "2026-11-25", "note": "Poster v2"}, follow_redirects=True)
    assert "Income updated." in response.text

    response = client.post("/income/3/delete", follow_redirects=True)
    assert "Income deleted." in response.text
    assert "Poster v2" not in response.text


def test_category_add_rename_and_delete(client):
    response = client.post("/categories/add", data={"name": "Books", "color": "#123456"}, follow_redirects=True)
    assert "Category added." in response.text

    response = client.post("/categories/add", data={"name": "books", "color": "#123456"}, follow_redirects=True)
    assert "You already have a category with this name." in response.text

    response = client.post("/categories/8/edit", data={"name": "Courses", "color": "#654321"}, follow_redirects=True)
    assert "Category updated." in response.text

    assert client.get("/categories/8/delete").status_code == 200
    response = client.post("/categories/8/delete", follow_redirects=True)
    assert "Category deleted." in response.text
    assert "Courses" not in response.text


def test_search_finds_expenses_and_income(client):
    response = client.get("/search/?q=UBER")
    assert "Uber to campus" in response.text

    response = client.get("/search/?q=salary")
    assert "November salary" in response.text

    response = client.get("/search/?q=nothing-matches-this")
    assert "Uber to campus" not in response.text


def test_budget_add_copy_and_delete(client):
    response = client.post("/budgets/add", data={"category_id": "5", "month": "2026-11", "limit_amount": "200", "alert_threshold": "80"}, follow_redirects=True)
    assert "Budget limit added." in response.text
    assert "Entertainment" in response.text

    response = client.post("/budgets/copy?month=2026-12", follow_redirects=True)
    assert "Copied 5 limit(s) from last month." in response.text

    response = client.post("/budgets/5/delete", follow_redirects=True)
    assert "Budget limit deleted." in response.text


def test_report_generate_view_and_export(client):
    response = client.post("/reports/generate", data={"start": "2026-11-01", "end": "2026-11-30"}, follow_redirects=True)
    assert "Report generated." in response.text
    assert "13,500.00" in response.text
    assert "6,321.50" in response.text

    response = client.get("/reports/1/export/csv")
    assert response.status_code == 200
    assert "BridgeBudget_report_2026-11-01_to_2026-11-30.csv" in response.headers["Content-Disposition"]
    assert response.data.decode("utf-8").startswith("Section,Item,Value")

    response = client.get("/reports/1/export/pdf")
    assert response.data.startswith(b"%PDF")

    assert client.get("/reports/1/export/xls").status_code == 400


def test_user_cannot_open_another_users_report(client):
    client.post("/reports/generate", data={"start": "2026-11-01", "end": "2026-11-30"})
    with client.session_transaction() as session:
        session["user_id"] = "2"

    assert client.get("/reports/1").status_code == 404
    assert client.get("/reports/1/export/pdf").status_code == 404


def test_budget_edit_and_duplicate_limit(client):
    response = client.post("/budgets/add", data={"category_id": "1", "month": "2026-11", "limit_amount": "50", "alert_threshold": "80"}, follow_redirects=True)
    assert "This category already has a limit for this month." in response.text

    assert client.get("/budgets/2/edit").status_code == 200
    response = client.post("/budgets/2/edit", data={"limit_amount": "1200", "alert_threshold": "75"}, follow_redirects=True)
    assert "Budget limit updated." in response.text
    assert "940.50 of 1200.00 spent" in response.text


def test_goals_add_money_edit_and_delete(client):
    response = client.post("/goals/add", data={"name": "Trip", "target_amount": "0", "target_date": ""}, follow_redirects=True)
    assert "Target must be greater than zero." in response.text

    response = client.post("/goals/add", data={"name": "Trip", "target_amount": "500", "target_date": ""}, follow_redirects=True)
    assert "Savings goal added." in response.text

    response = client.post("/goals/2/add-money", data={"amount": "-5"}, follow_redirects=True)
    assert "Amount must be greater than zero." in response.text

    response = client.post("/goals/2/add-money", data={"amount": "500"}, follow_redirects=True)
    assert "Money added to your goal." in response.text
    assert "Completed" in response.text

    assert client.get("/goals/2/edit").status_code == 200
    response = client.post("/goals/2/edit", data={"name": "Big trip", "target_amount": "800", "target_date": ""}, follow_redirects=True)
    assert "Savings goal updated." in response.text

    response = client.post("/goals/2/delete", follow_redirects=True)
    assert "Savings goal deleted." in response.text


def test_user_cannot_change_another_users_goal(client):
    with client.session_transaction() as session:
        session["user_id"] = "2"

    assert "Savings goal not found." in client.post("/goals/1/add-money", data={"amount": "5"}, follow_redirects=True).text
    assert "Savings goal not found." in client.get("/goals/1/edit", follow_redirects=True).text
    assert "Savings goal not found." in client.post("/goals/1/delete", follow_redirects=True).text
