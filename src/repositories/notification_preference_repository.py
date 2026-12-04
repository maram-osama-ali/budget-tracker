
from core.file_singleton import FileManager


class NotificationPreferenceRepository:
    """Manage each user's notification preferences."""

    def __init__(self):
        self.file_manager = FileManager()
        self.file_name = "notification_preferences"

    def get_by_user(self, user_id):
        preferences = self.file_manager.read_all(self.file_name)

        return [
            item for item in preferences
            if item["user_id"] == str(user_id)
        ]

    def get_preference(self, user_id, notification_type):
        preferences = self.get_by_user(user_id)

        for item in preferences:
            if item["type"] == notification_type:
                return item

        return None

    def is_enabled(self, user_id, notification_type):
        preference = self.get_preference(user_id, notification_type)

        # Notifications are enabled by default.
        if preference is None:
            return True

        return preference["is_enabled"].lower() == "true"

    def set_preference(self, user_id, notification_type, is_enabled):
        preference = self.get_preference(user_id, notification_type)

        value = "true" if is_enabled else "false"

        if preference:
            return self.file_manager.update(
                self.file_name,
                "preference_id",
                preference["preference_id"],
                {"is_enabled": value}
            )

        record = {
            "user_id": user_id,
            "type": notification_type,
            "is_enabled": value
        }

        return self.file_manager.insert(
            self.file_name,
            "preference_id",
            record
        )
