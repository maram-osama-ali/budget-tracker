
import csv
import pytest

import config
from models.settlement import Settlement
from repositories.settlement_repository import SettlementRepository


HEADERS = [
    "settlement_id",
    "group_id",
    "payer_id",
    "payee_id",
    "amount",
    "settlement_date",
    "status",
    "note",
    "reject_reason",
    "created_at",
    "resolved_at",
    "reminder_sent_at"
]


@pytest.fixture
def repository(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA_DIR", str(tmp_path))

    file_path = tmp_path / "settlements.csv"

    with open(file_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(HEADERS)

    return SettlementRepository()


def create_settlement():
    return Settlement(
        settlement_id="",
        group_id="10",
        payer_id="2",
        payee_id="1",
        amount="100",
        settlement_date="2026-12-17"
    )


def test_valid_settlement():
    settlement = create_settlement()
    assert settlement.validate() is True


def test_settlement_cannot_pay_itself():
    settlement = Settlement(
        settlement_id="1",
        group_id="10",
        payer_id="1",
        payee_id="1",
        amount="100",
        settlement_date="2026-12-17"
    )

    with pytest.raises(ValueError):
        settlement.validate()


def test_settlement_amount_must_be_positive():
    settlement = Settlement(
        settlement_id="1",
        group_id="10",
        payer_id="2",
        payee_id="1",
        amount="0",
        settlement_date="2026-12-17"
    )

    with pytest.raises(ValueError):
        settlement.validate()


def test_add_settlement(repository):
    settlement = create_settlement()

    settlement_id = repository.add(settlement)

    saved = repository.get_by_id(settlement_id)

    assert saved is not None
    assert saved.status == "pending"


def test_confirm_settlement(repository):
    settlement_id = repository.add(create_settlement())

    result = repository.confirm(settlement_id)

    saved = repository.get_by_id(settlement_id)

    assert result is True
    assert saved.status == "confirmed"


def test_reject_settlement(repository):
    settlement_id = repository.add(create_settlement())

    result = repository.reject(settlement_id, "Incorrect amount")

    saved = repository.get_by_id(settlement_id)

    assert result is True
    assert saved.status == "rejected"
    assert saved.reject_reason == "Incorrect amount"


def test_reject_requires_reason(repository):
    settlement_id = repository.add(create_settlement())

    with pytest.raises(ValueError):
        repository.reject(settlement_id, "")
