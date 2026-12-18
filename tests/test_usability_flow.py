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
    test_client = make_app().test_client()
    with test_client.session_transaction() as session:
        session["user_id"] = "1"
    return test_client


def test_add_expense_is_reachable_from_home_and_every_field_has_a_label(client):
    home = client.get("/")
    assert 'href="/expenses/add"' in home.text

    form = client.get("/expenses/add").text
    assert "Skip to main content" in form
    assert "<h1" in form
    for field in ["title", "amount", "expense_date", "category_id", "payment_method", "note"]:
        assert f'for="{field}"' in form
        assert f'id="{field}"' in form


def test_add_expense_takes_one_form_and_one_click(client):
    response = client.post("/expenses/add", data={
        "title": "Lunch",
        "amount": "50",
        "expense_date": "2026-11-28",
        "category_id": "1",
        "payment_method": "cash",
        "note": "",
    })
    assert response.status_code == 302

    page = client.get(response.headers["Location"]).text
    assert "Expense added." in page
    assert "Lunch" in page
