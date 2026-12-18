import bcrypt
import pytest

from app import create_app
from repositories.repository_factory import RepositoryFactory


class FakeUserRepository:
    def __init__(self):
        self.user = {
            "user_id": "1",
            "full_name": "Test User",
            "email": "test@example.com",
            "password_hash": bcrypt.hashpw(
                b"OldPass123",
                bcrypt.gensalt()
            ).decode("utf-8"),
            "currency": "EGP",
            "avatar_path": "",
            "budget_month_start": "1",
            "notification_prefs": "{}",
            "failed_login_count": "0",
            "locked_until": "",
            "created_at": "2026-12-18 08:00:00"
        }

    def get_by_id(self, user_id):
        if str(user_id) == "1":
            return self.user
        return None

    def update(self, user_id, changes):
        self.user.update(changes)
        return True


class FakeEmptyRepository:
    def get_by_user(self, user_id, **kwargs):
        return []

    def get_for_user(self, user_id):
        return []

    def get_by_creator(self, user_id):
        return []

    def get_by_group(self, group_id):
        return []

    def get_by_id(self, record_id):
        return None


@pytest.fixture
def setup_app(monkeypatch):
    user_repo = FakeUserRepository()

    def fake_get_repository(entity_type):
        if entity_type == "user":
            return user_repo
        return FakeEmptyRepository()

    monkeypatch.setattr(
        RepositoryFactory,
        "get_repository",
        staticmethod(fake_get_repository)
    )

    app = create_app(test_config={
        "TESTING": True,
        "SECRET_KEY": "test-secret-key"
    })

    client = app.test_client()
    return app, client, user_repo


def login_client(client):
    with client.session_transaction() as session:
        session["user_id"] = "1"
        session["full_name"] = "Test User"


def test_change_password_success(setup_app):
    app, client, user_repo = setup_app
    login_client(client)

    response = client.post(
        "/profile/change-password",
        data={
            "current_password": "OldPass123",
            "new_password": "NewPass456",
            "confirm_password": "NewPass456"
        }
    )

    assert response.status_code == 302
    assert bcrypt.checkpw(
        b"NewPass456",
        user_repo.user["password_hash"].encode("utf-8")
    )


def test_change_password_wrong_current_password(setup_app):
    app, client, user_repo = setup_app
    login_client(client)

    old_hash = user_repo.user["password_hash"]

    response = client.post(
        "/profile/change-password",
        data={
            "current_password": "WrongPass123",
            "new_password": "NewPass456",
            "confirm_password": "NewPass456"
        }
    )

    assert response.status_code == 200
    assert user_repo.user["password_hash"] == old_hash


def test_change_password_weak_password(setup_app):
    app, client, user_repo = setup_app
    login_client(client)

    old_hash = user_repo.user["password_hash"]

    response = client.post(
        "/profile/change-password",
        data={
            "current_password": "OldPass123",
            "new_password": "weak",
            "confirm_password": "weak"
        }
    )

    assert response.status_code == 200
    assert user_repo.user["password_hash"] == old_hash
