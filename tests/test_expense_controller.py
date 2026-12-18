import pytest
from unittest.mock import MagicMock, patch

from models.expense import Expense


def make_expense(**overrides):
    data = {
        "expense_id": "1",
        "user_id": "1",
        "category_id": "2",
        "title": "Lunch",
        "amount": "50",
        "expense_date": "2025-01-10",
        "payment_method": "cash",
    }
    data.update(overrides)
    return Expense(**data)


VALID_FORM = {
    "title": "Lunch",
    "amount": "50",
    "expense_date": "2025-01-10",
    "category_id": "2",
    "payment_method": "cash",
    "note": "",
}


@pytest.fixture
def repo():
    with patch("controllers.expense_controller.RepositoryFactory") as factory, \
         patch("controllers.expense_controller.current_user_id", return_value=1), \
         patch("controllers.expense_controller.render_template", return_value="page"):
        mock_repo = MagicMock()
        factory.get_repository.return_value = mock_repo
        yield mock_repo


def test_list_expenses_route(client, repo):
    repo.get_by_user.return_value = [make_expense()]
    repo.get_recently_deleted.return_value = []
    response = client.get("/expenses/")
    assert response.status_code == 200


def test_add_expense_get(client, repo):
    response = client.get("/expenses/add")
    assert response.status_code == 200


def test_add_expense_valid(client, repo):
    response = client.post("/expenses/add", data=VALID_FORM)
    assert response.status_code == 302
    repo.add.assert_called_once()


def test_add_expense_missing_title(client, repo):
    form = dict(VALID_FORM, title="")
    response = client.post("/expenses/add", data=form)
    assert response.status_code == 200
    repo.add.assert_not_called()


def test_add_expense_negative_amount(client, repo):
    form = dict(VALID_FORM, amount="-5")
    client.post("/expenses/add", data=form)
    repo.add.assert_not_called()


def test_add_expense_future_date(client, repo):
    form = dict(VALID_FORM, expense_date="2999-01-01")
    client.post("/expenses/add", data=form)
    repo.add.assert_not_called()


def test_edit_expense_not_found(client, repo):
    repo.get_by_id.return_value = None
    response = client.get("/expenses/99/edit")
    assert response.status_code == 302


def test_edit_expense_other_user(client, repo):
    repo.get_by_id.return_value = make_expense(user_id="2")
    client.post("/expenses/1/edit", data=VALID_FORM)
    repo.update.assert_not_called()


def test_edit_expense_shared_bill_blocked(client, repo):
    repo.get_by_id.return_value = make_expense(share_id="5")
    client.post("/expenses/1/edit", data=VALID_FORM)
    repo.update.assert_not_called()


def test_edit_expense_valid(client, repo):
    repo.get_by_id.return_value = make_expense()
    response = client.post("/expenses/1/edit", data=VALID_FORM)
    assert response.status_code == 302
    repo.update.assert_called_once()


def test_delete_expense(client, repo):
    repo.get_by_id.return_value = make_expense()
    response = client.post("/expenses/1/delete")
    assert response.status_code == 302
    repo.soft_delete.assert_called_once_with(1)


def test_delete_expense_shared_bill_blocked(client, repo):
    repo.get_by_id.return_value = make_expense(share_id="5")
    client.post("/expenses/1/delete")
    repo.soft_delete.assert_not_called()


def test_undo_delete_within_window(client, repo):
    repo.get_by_id.return_value = make_expense()
    repo.can_undo.return_value = True
    client.post("/expenses/1/undo")
    repo.undo_delete.assert_called_once_with(1)


def test_undo_delete_after_window(client, repo):
    repo.get_by_id.return_value = make_expense()
    repo.can_undo.return_value = False
    client.post("/expenses/1/undo")
    repo.undo_delete.assert_not_called()
