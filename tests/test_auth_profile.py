import os
import shutil

import bcrypt
import pytest

import config

SEED_DIR = os.path.join(os.path.dirname(__file__), "..", "src", "seed")


@pytest.fixture
def client(tmp_path, monkeypatch):
    for name in os.listdir(SEED_DIR):
        if name.endswith(".csv"):
            shutil.copy(os.path.join(SEED_DIR, name), tmp_path / name)

    monkeypatch.setattr(config, "DATA_DIR", str(tmp_path))

    from app import app

    app.config["TESTING"] = True
    app.config["SECRET_KEY"] = "test-secret-key"

    return app.test_client()


def create_user():
    from repositories.repository_factory import RepositoryFactory

    password_hash = bcrypt.hashpw(
        b"Password123", bcrypt.gensalt()
    ).decode("utf-8")

    return RepositoryFactory.get_repository("user").create({
        "full_name": "Test User",
        "email": "test@example.com",
        "password_hash": password_hash,
        "currency": "EGP",
        "avatar_path": "",
        "budget_month_start": 1,
        "notification_prefs": "{}",
        "failed_login_count": 0,
        "locked_until": "",
        "created_at": "2026-12-18 10:00:00",
    })


def test_registration_saves_hashed_password(client):
    response = client.post("/auth/register", data={
        "full_name": "New User",
        "email": "new@example.com",
        "password": "Password123",
        "currency": "EGP",
    })

    assert response.status_code == 302

    from repositories.repository_factory import RepositoryFactory

    user = RepositoryFactory.get_repository("user").get_by_email(
        "new@example.com"
    )

    assert user is not None
    assert user["password_hash"] != "Password123"
    assert bcrypt.checkpw(
        b"Password123", user["password_hash"].encode("utf-8")
    )


def test_registration_rejects_duplicate_email(client):
    create_user()

    response = client.post("/auth/register", data={
        "full_name": "Another User",
        "email": "test@example.com",
        "password": "Password123",
        "currency": "EGP",
    })

    assert response.status_code == 200


def test_login_with_correct_password(client):
    user_id = create_user()

    response = client.post("/auth/login", data={
        "email": "test@example.com",
        "password": "Password123",
    })

    assert response.status_code == 302

    with client.session_transaction() as session:
        assert session["user_id"] == str(user_id)
        assert session.permanent is True


def test_login_rejects_wrong_password(client):
    create_user()

    response = client.post("/auth/login", data={
        "email": "test@example.com",
        "password": "Wrong123",
    })

    assert response.status_code == 200

    with client.session_transaction() as session:
        assert "user_id" not in session


def test_login_locks_account_after_five_failures(client):
    create_user()

    for attempt in range(5):
        client.post("/auth/login", data={
            "email": "test@example.com",
            "password": "Wrong123",
        })

    from repositories.repository_factory import RepositoryFactory

    user = RepositoryFactory.get_repository("user").get_by_email(
        "test@example.com"
    )

    assert user["failed_login_count"] == "5"
    assert user["locked_until"] != ""


def test_profile_requires_login(client):
    response = client.get("/profile/")

    assert response.status_code == 302
    assert "/auth/login" in response.location


def test_profile_updates_user_details(client):
    user_id = create_user()

    with client.session_transaction() as session:
        session["user_id"] = user_id
        session["full_name"] = "Test User"

    response = client.post("/profile/", data={
        "full_name": "Updated User",
        "email": "test@example.com",
        "currency": "USD",
        "budget_month_start": "5",
    })

    assert response.status_code == 302

    from repositories.repository_factory import RepositoryFactory

    user = RepositoryFactory.get_repository("user").get_by_id(user_id)

    assert user["full_name"] == "Updated User"
    assert user["currency"] == "USD"
    assert user["budget_month_start"] == "5"
