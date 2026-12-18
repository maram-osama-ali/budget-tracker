import pytest
from repositories.notification_repository import NotificationRepository


class FakeFileManager:
    def __init__(self):
        self.data = []
        self.next_id = 1

    def insert(self, file_name, id_field, record):
        new_record = {key: str(value) for key, value in record.items()}
        new_record[id_field] = str(self.next_id)
        self.data.append(new_record)

        inserted_id = str(self.next_id)
        self.next_id += 1
        return inserted_id

    def find_by_id(self, file_name, id_field, record_id):
        for record in self.data:
            if record[id_field] == str(record_id):
                return record
        return None

    def read_all(self, file_name):
        return [record.copy() for record in self.data]

    def update(self, file_name, id_field, record_id, changes):
        record = self.find_by_id(file_name, id_field, record_id)

        if record is None:
            return False

        record.update({key: str(value) for key, value in changes.items()})
        return True

    def delete(self, file_name, id_field, record_id):
        record = self.find_by_id(file_name, id_field, record_id)

        if record is None:
            return False

        self.data.remove(record)
        return True



@pytest.fixture
def notification_repo(monkeypatch):

    class FakePreferenceRepository:
        def is_enabled(self, user_id, notification_type):
            return True

    monkeypatch.setattr(
        "repositories.notification_repository.NotificationPreferenceRepository",
        FakePreferenceRepository
    )

    repo = NotificationRepository()
    repo.file_manager = FakeFileManager()
    return repo


def test_create_notification(notification_repo):
    notification_id = notification_repo.create(
        1, "invitation", "You have a new group invitation"
    )

    notification = notification_repo.get_by_id(notification_id)

    assert notification is not None
    assert notification["user_id"] == "1"
    assert notification["type"] == "invitation"
    assert notification["is_read"] == "false"


def test_get_notifications_by_user(notification_repo):
    notification_repo.create(1, "invitation", "Message 1")
    notification_repo.create(2, "budget_alert", "Message 2")
    notification_repo.create(1, "new_bill", "Message 3")

    notifications = notification_repo.get_by_user(1)

    assert len(notifications) == 2
    assert all(n["user_id"] == "1" for n in notifications)


def test_get_unread_notifications(notification_repo):
    notification_repo.create(1, "invitation", "First message")
    notification_repo.create(1, "new_bill", "Second message")

    notifications = notification_repo.get_by_user(1)
    notification_repo.mark_as_read(notifications[0]["notification_id"])

    unread = notification_repo.get_unread(1)

    assert len(unread) == 1
    assert unread[0]["is_read"] == "false"


def test_count_unread_notifications(notification_repo):
    notification_repo.create(1, "invitation", "First message")
    notification_repo.create(1, "new_bill", "Second message")
    notification_repo.create(2, "budget_alert", "Other user's message")

    assert notification_repo.count_unread(1) == 2
    assert notification_repo.count_unread(2) == 1


def test_mark_as_read(notification_repo):
    notification_id = notification_repo.create(1, "invitation", "Test message")

    result = notification_repo.mark_as_read(notification_id)
    notification = notification_repo.get_by_id(notification_id)

    assert result is True
    assert notification["is_read"] == "true"


def test_mark_all_as_read(notification_repo):
    notification_repo.create(1, "invitation", "First message")
    notification_repo.create(1, "new_bill", "Second message")
    notification_repo.create(2, "budget_alert", "Other user's message")

    updated_count = notification_repo.mark_all_as_read(1)

    assert updated_count == 2
    assert notification_repo.count_unread(1) == 0
    assert notification_repo.count_unread(2) == 1


def test_delete_notification(notification_repo):
    notification_id = notification_repo.create(1, "invitation", "Test message")

    result = notification_repo.delete(notification_id)

    assert result is True
    assert notification_repo.get_by_id(notification_id) is None

def test_notification_not_created_when_preference_disabled(
    notification_repo, monkeypatch
):
    class FakePreferenceRepository:
        def is_enabled(self, user_id, notification_type):
            return False

    monkeypatch.setattr(
        "repositories.notification_repository.NotificationPreferenceRepository",
        FakePreferenceRepository
    )

    notification_id = notification_repo.create(
        1,
        "budget_alert",
        "You have exceeded your budget"
    )

    assert notification_id is None
    assert notification_repo.get_by_user(1) == []