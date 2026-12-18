
import csv
import io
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


# FR-23: Change Password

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


# FR-24: Export My Data

def test_export_data_returns_csv(setup_app):

    app, client, user_repo = setup_app
    login_client(client)

    response = client.get("/profile/export-data")

    assert response.status_code == 200
    assert "text/csv" in response.content_type
    assert "attachment" in response.headers["Content-Disposition"]

    content = response.data.decode("utf-8-sig")
    rows = list(csv.DictReader(io.StringIO(content)))

    assert rows
    assert all(row["record_type"] == "account" for row in rows)

    exported_text = response.data.decode("utf-8-sig")
    assert "test@example.com" in exported_text
    assert user_repo.user["password_hash"] not in exported_text
    assert "password_hash" not in exported_text


def test_export_data_requires_login(setup_app):

    app, client, user_repo = setup_app

    response = client.get("/profile/export-data")

    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]


# Application Factory

def test_create_app_with_test_config():

    app = create_app(test_config={
        "TESTING": True,
        "SECRET_KEY": "custom-test-key"
    })

    assert app.testing is True
    assert app.config["SECRET_KEY"] == "custom-test-key"


def test_create_app_registers_blueprints():

    app = create_app(test_config={
        "TESTING": True,
        "SECRET_KEY": "test-secret-key"
    })

    registered_blueprints = app.blueprints.keys()

    assert "auth" in registered_blueprints
    assert "profile" in registered_blueprints
    assert "expense" in registered_blueprints
    assert "group" in registered_blueprints




# Application Factory Configurations

def test_development_config():
    from config import DevelopmentConfig

    app = create_app(DevelopmentConfig)

    assert app.config["DEBUG"] is True
    assert app.config["TESTING"] is False


def test_testing_config():
    from config import TestingConfig

    app = create_app(TestingConfig)

    assert app.config["TESTING"] is True
    assert app.config["DEBUG"] is False


def test_production_config(monkeypatch):
    from config import ProductionConfig

    monkeypatch.setattr(ProductionConfig, "SECRET_KEY", "production-key")
    app = create_app(ProductionConfig)

    assert app.config["DEBUG"] is False
    assert app.config["TESTING"] is False