"""Shared setup for Member 3's tests (groups, shared bills, notifications).

Every test gets its own temporary copy of the seed CSV files, so the real data
in src/data is never touched. Import the fixture in a test file with:

    from _bill_fixtures import bill_env  # noqa: F401
"""
import os
import shutil
from types import SimpleNamespace

import pytest

import config

SEED_DIR = os.path.join(os.path.dirname(__file__), "..", "src", "seed")


@pytest.fixture
def bill_env(tmp_path, monkeypatch):
    """A group of three members: Eman (admin), Hager and Aya (members)."""
    for name in os.listdir(SEED_DIR):
        if name.endswith(".csv"):
            shutil.copy(os.path.join(SEED_DIR, name), tmp_path / name)
    monkeypatch.setattr(config, "DATA_DIR", str(tmp_path))

    from repositories.repository_factory import RepositoryFactory as F

    users = F.get_repository("user")
    ids = [
        users.create({"full_name": name, "email": f"{name.lower()}@example.com",
                      "password_hash": "x", "currency": "EGP"})
        for name in ("Eman", "Hager", "Aya")
    ]
    group_id = F.get_repository("group").create(
        "Flat 12", "Shared flat", "EGP", ids[0], "2026-11-01 10:00:00")
    memberships = F.get_repository("membership")
    member_ids = [
        memberships.create(ids[0], group_id, role="admin", joined_at="2026-11-01 10:00:00"),
        memberships.create(ids[1], group_id, role="member", joined_at="2026-11-01 10:05:00"),
        memberships.create(ids[2], group_id, role="member", joined_at="2026-11-01 10:10:00"),
    ]
    return SimpleNamespace(
        data_dir=tmp_path, group_id=group_id, user_ids=ids, member_ids=member_ids,
        outsider_id=users.create({"full_name": "Outsider", "email": "out@example.com",
                                  "password_hash": "x", "currency": "EGP"}),
    )


def login(client, user_id):
    with client.session_transaction() as session:
        session["user_id"] = int(user_id)
        session["full_name"] = "Test user"
    return client


def bill_form(env, **overrides):
    """A valid form for a 300.00 equal bill between the three members."""
    form = {
        "title": "Electricity", "total_amount": "300.00",
        "bill_date": "2026-11-05", "category_id": "4",       # 4 = Utilities
        "paid_by": str(env.member_ids[0]), "split_method": "equal", "note": "",
    }
    for mid in env.member_ids:
        form[f"include_{mid}"] = "1"
    form.update(overrides)
    return form
