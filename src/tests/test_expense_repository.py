import pytest
from datetime import datetime, timedelta
from unittest.mock import patch

from repositories.expense_repository import ExpenseRepository, TIMESTAMP_FORMAT


def make_row(**overrides):
    row = {
        "expense_id": "1",
        "user_id": "1",
        "category_id": "2",
        "title": "Lunch",
        "amount": "50",
        "expense_date": "2025-01-10",
        "payment_method": "cash",
        "note": "",
        "rule_id": "",
        "share_id": "",
        "is_deleted": "0",
        "deleted_at": "",
        "created_at": "",
        "updated_at": "",
    }
    row.update(overrides)
    return row


@pytest.fixture
def repo_and_file():
    with patch("repositories.expense_repository.FileManager") as fm_class:
        yield ExpenseRepository(), fm_class.return_value


def test_get_by_user_filters_user(repo_and_file):
    repo, fm = repo_and_file
    fm.read_all.return_value = [
        make_row(expense_id="1", user_id="1"),
        make_row(expense_id="2", user_id="2"),
    ]
    result = repo.get_by_user(1)
    assert len(result) == 1
    assert result[0].id == 1


def test_get_by_user_hides_deleted(repo_and_file):
    repo, fm = repo_and_file
    fm.read_all.return_value = [
        make_row(expense_id="1"),
        make_row(expense_id="2", is_deleted="1"),
    ]
    assert len(repo.get_by_user(1)) == 1
    assert len(repo.get_by_user(1, include_deleted=True)) == 2


def test_get_by_user_sorted_newest_first(repo_and_file):
    repo, fm = repo_and_file
    fm.read_all.return_value = [
        make_row(expense_id="1", expense_date="2025-01-01"),
        make_row(expense_id="2", expense_date="2025-03-01"),
    ]
    result = repo.get_by_user(1)
    assert [e.id for e in result] == [2, 1]


def test_get_by_id_found(repo_and_file):
    repo, fm = repo_and_file
    fm.find_by_id.return_value = make_row(expense_id="7")
    assert repo.get_by_id(7).id == 7


def test_get_by_id_not_found(repo_and_file):
    repo, fm = repo_and_file
    fm.find_by_id.return_value = None
    assert repo.get_by_id(99) is None


def test_add_inserts_row(repo_and_file):
    repo, fm = repo_and_file
    fm.insert.return_value = 5
    new_id = repo.add(1, 2, "Taxi", 30, "2025-01-10", "card", "ride")
    assert new_id == 5
    row = fm.insert.call_args[0][2]
    assert row["title"] == "Taxi"
    assert row["is_deleted"] == "0"
    assert row["share_id"] == ""


def test_update_sets_updated_at(repo_and_file):
    repo, fm = repo_and_file
    repo.update(1, {"title": "New"})
    changes = fm.update.call_args[0][3]
    assert changes["title"] == "New"
    assert "updated_at" in changes


def test_soft_delete_marks_deleted(repo_and_file):
    repo, fm = repo_and_file
    repo.soft_delete(1)
    changes = fm.update.call_args[0][3]
    assert changes["is_deleted"] == "1"
    assert changes["deleted_at"] != ""


def test_undo_delete_restores(repo_and_file):
    repo, fm = repo_and_file
    repo.undo_delete(1)
    changes = fm.update.call_args[0][3]
    assert changes == {"is_deleted": "0", "deleted_at": ""}


def test_can_undo_within_window(repo_and_file):
    repo, fm = repo_and_file
    now = datetime.now().strftime(TIMESTAMP_FORMAT)
    fm.find_by_id.return_value = make_row(is_deleted="1", deleted_at=now)
    assert repo.can_undo(repo.get_by_id(1)) is True


def test_can_undo_after_window(repo_and_file):
    repo, fm = repo_and_file
    old = (datetime.now() - timedelta(seconds=60)).strftime(TIMESTAMP_FORMAT)
    fm.find_by_id.return_value = make_row(is_deleted="1", deleted_at=old)
    assert repo.can_undo(repo.get_by_id(1)) is False


def test_can_undo_not_deleted(repo_and_file):
    repo, fm = repo_and_file
    fm.find_by_id.return_value = make_row()
    assert repo.can_undo(repo.get_by_id(1)) is False


def test_recently_deleted_only_in_window(repo_and_file):
    repo, fm = repo_and_file
    now = datetime.now().strftime(TIMESTAMP_FORMAT)
    old = (datetime.now() - timedelta(seconds=60)).strftime(TIMESTAMP_FORMAT)
    fm.read_all.return_value = [
        make_row(expense_id="1", is_deleted="1", deleted_at=now),
        make_row(expense_id="2", is_deleted="1", deleted_at=old),
        make_row(expense_id="3"),
    ]
    result = repo.get_recently_deleted(1)
    assert [e.id for e in result] == [1]
