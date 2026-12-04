
"""Repository for managing user notifications."""

from core.file_singleton import FileManager
from datetime import datetime
from repositories.notification_preference_repository import (
    NotificationPreferenceRepository
)


class NotificationRepository:

    def __init__(self):
        self.file_manager = FileManager()
        self.file_name = "notifications"

    def create(self, user_id, notification_type, message, ref_type="", ref_id=""):
        preferences = NotificationPreferenceRepository()

        # Do not create the notification if the user disabled this type.
        if not preferences.is_enabled(user_id, notification_type):
            return None

        notification = {
            "user_id": user_id,
            "type": notification_type,
            "message": message,
            "ref_type": ref_type,
            "ref_id": ref_id,
            "is_read": "false",
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

        return self.file_manager.insert(
            self.file_name,
            "notification_id",
            notification
        )

    def get_by_id(self, notification_id):
        return self.file_manager.find_by_id(
            self.file_name,
            "notification_id",
            notification_id
        )

    def get_by_user(self, user_id):
        notifications = self.file_manager.read_all(self.file_name)

        user_notifications = [
            notification
            for notification in notifications
            if notification["user_id"] == str(user_id)
        ]

        return sorted(
            user_notifications,
            key=lambda item: item["created_at"],
            reverse=True
        )

    def get_unread(self, user_id):
        return [
            notification
            for notification in self.get_by_user(user_id)
            if notification["is_read"].lower() == "false"
        ]

    def count_unread(self, user_id):
        return len(self.get_unread(user_id))

    def mark_as_read(self, notification_id):
        return self.file_manager.update(
            self.file_name,
            "notification_id",
            notification_id,
            {"is_read": "true"}
        )

    def mark_all_as_read(self, user_id):
        notifications = self.get_unread(user_id)

        for notification in notifications:
            self.mark_as_read(notification["notification_id"])

        return len(notifications)

    def delete(self, notification_id):
        return self.file_manager.delete(
            self.file_name,
            "notification_id",
            notification_id
        )
