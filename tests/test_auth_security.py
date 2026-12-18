
import bcrypt
import pytest

from app import create_app
import controllers.auth_controller as auth_controller


class FakeUserRepository:

    def __init__(self):
        self.users = []

    def get_by_email(self, email):
        for user in self.users:
            if user["email"] == email:
                return user
        return None

    def create(self, user_data):
        user_data["user_id"] = "1"
        self.users.append(user_data)
        return "1"

    def update(self, user_id, changes):
        for user in self.users:
            if user["user_id"] == str(user_id):
                user.update(changes)
                return True
        return False


@pytest.fixture
def setup_app(monkeypatch):
    repository = FakeUserRepository()

    def get_fake_repository(entity):
        return repository

    monkeypatch.setattr(
        auth_controller.RepositoryFactory,
        "get_repository",
        get_fake_repository
    )

    app = create_app(test_config={
        "TESTING": True,
        "SECRET_KEY": "test-secret-key"
    })

    return app.test_client(), repository


def test_password_is_stored_as_hash(setup_app):
    client, repository = setup_app

    password = "Password123"

    client.post("/auth/register", data={
        "full_name": "Test User",
        "email": "test@example.com",
        "password": password,
        "currency": "EGP"
    })

    saved_user = repository.users[0]

    assert saved_user["password_hash"] != password

    assert bcrypt.checkpw(
        password.encode("utf-8"),
        saved_user["password_hash"].encode("utf-8")
    )


def test_account_locks_after_five_failed_attempts(setup_app):
    client, repository = setup_app

    password_hash = bcrypt.hashpw(
        "Password123".encode("utf-8"),
        bcrypt.gensalt()
    ).decode("utf-8")

    repository.users.append({
        "user_id": "1",
        "full_name": "Test User",
        "email": "test@example.com",
        "password_hash": password_hash,
        "failed_login_count": 0,
        "locked_until": ""
    })

    for attempt in range(5):
        client.post("/auth/login", data={
            "email": "test@example.com",
            "password": "WrongPassword123"
        })

    user = repository.users[0]

    assert user["failed_login_count"] == 5
    assert user["locked_until"] != ""


def test_unauthenticated_user_cannot_access_home(setup_app):
    client, repository = setup_app

    response = client.get("/")

    assert response.status_code == 302
    assert "/auth/login" in response.location
