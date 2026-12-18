import csv
import pytest
from unittest.mock import patch
import io
from repositories.repository_factory import RepositoryFactory
from repositories.expense_repository import ExpenseRepository

FIELDS = [
    "expense_id", "user_id", "category_id", "title", "amount", "expense_date",
    "payment_method", "note", "rule_id", "share_id", "is_deleted",
    "deleted_at", "created_at", "updated_at", "receipt_path",
]


class CsvFileManager:
    def __init__(self, path):
        self.path = path

    def read_all(self, entity):
        with open(self.path, newline="") as f:
            return list(csv.DictReader(f))

    def write_all(self, rows):
        with open(self.path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(rows)

    def find_by_id(self, entity, id_field, value):
        for row in self.read_all(entity):
            if row[id_field] == str(value):
                return row
        return None

    def insert(self, entity, id_field, row):
        rows = self.read_all(entity)
        new_id = max([int(r[id_field]) for r in rows], default=0) + 1
        new_row = {field: "" for field in FIELDS}
        new_row.update({k: str(v) for k, v in row.items()})
        new_row[id_field] = str(new_id)
        rows.append(new_row)
        self.write_all(rows)
        return new_id

    def update(self, entity, id_field, value, changes):
        rows = self.read_all(entity)
        for row in rows:
            if row[id_field] == str(value):
                row.update({k: str(v) for k, v in changes.items()})
        self.write_all(rows)


def seed(path, rows):
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        for row in rows:
            full = {field: "" for field in FIELDS}
            full.update(row)
            writer.writerow(full)


def sample_row(**overrides):
    row = {
        "expense_id": "1",
        "user_id": "1",
        "category_id": "2",
        "title": "Lunch",
        "amount": "50",
        "expense_date": "2025-01-10",
        "payment_method": "cash",
        "is_deleted": "0",
    }
    row.update(overrides)
    return row


@pytest.fixture
def csv_path(tmp_path):
    path = str(tmp_path / "expenses.csv")
    seed(path, [])
    manager = CsvFileManager(path)
    with patch("repositories.expense_repository.FileManager", return_value=manager), \
         patch("controllers.expense_controller.current_user_id", return_value=1):
        yield path


FORM = {
    "title": "Taxi",
    "amount": "30",
    "expense_date": "2025-01-11",
    "category_id": "2",
    "payment_method": "card",
    "note": "",
}


def test_factory_returns_expense_repo(csv_path):
    assert isinstance(RepositoryFactory.get_repository("expense"), ExpenseRepository)


def test_integration_list_route(client, csv_path):
    seed(csv_path, [sample_row(title="Lunch")])
    response = client.get("/expenses/")
    assert response.status_code == 200
    assert b"Lunch" in response.data


def test_integration_add_expense(client, csv_path):
    response = client.post("/expenses/add", data=FORM)
    assert response.status_code == 302
    rows = CsvFileManager(csv_path).read_all("expenses")
    assert len(rows) == 1
    assert rows[0]["title"] == "Taxi"


def test_integration_edit_expense(client, csv_path):
    seed(csv_path, [sample_row()])
    client.post("/expenses/1/edit", data=FORM)
    rows = CsvFileManager(csv_path).read_all("expenses")
    assert rows[0]["title"] == "Taxi"
    assert rows[0]["amount"] == "30"


def test_integration_delete_and_undo(client, csv_path):
    seed(csv_path, [sample_row()])
    client.post("/expenses/1/delete")
    rows = CsvFileManager(csv_path).read_all("expenses")
    assert rows[0]["is_deleted"] == "1"
    client.post("/expenses/1/undo")
    rows = CsvFileManager(csv_path).read_all("expenses")
    assert rows[0]["is_deleted"] == "0"


def test_integration_shared_bill_cannot_be_deleted(client, csv_path):
    seed(csv_path, [sample_row(share_id="9")])
    client.post("/expenses/1/delete")
    rows = CsvFileManager(csv_path).read_all("expenses")
    assert rows[0]["is_deleted"] == "0"


def test_integration_add_expense_with_receipt(client, csv_path, tmp_path):
    receipts_dir = tmp_path / "receipts"

    data = {
        **FORM,
        "receipt": (io.BytesIO(b"fake image content"), "receipt.jpg"),
    }

    with patch(
        "controllers.expense_controller.config.RECEIPTS_FOLDER",
        str(receipts_dir)
    ):
        response = client.post(
            "/expenses/add",
            data=data,
            content_type="multipart/form-data"
        )

    assert response.status_code == 302

    rows = CsvFileManager(csv_path).read_all("expenses")

    assert len(rows) == 1
    assert rows[0]["receipt_path"].startswith("uploads/receipts/")
    assert len(list(receipts_dir.iterdir())) == 1