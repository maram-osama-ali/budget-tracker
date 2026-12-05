
"""Repository for managing groups."""

from core.file_singleton import FileManager


class GroupRepository:

    def __init__(self):
        self.file_manager = FileManager()
        self.file_name = "groups"

    def create(self, name, description, currency, created_by, created_at):
        group = {
            "name": name,
            "description": description,
            "currency": currency,
            "status": "active",
            "created_by": created_by,
            "created_at": created_at
        }

        return self.file_manager.insert(
            self.file_name, "group_id", group
        )

    def get_by_id(self, group_id):
        return self.file_manager.find_by_id(
            self.file_name, "group_id", group_id
        )

    def get_all(self):
        return self.file_manager.read_all(self.file_name)

    def get_by_creator(self, user_id):
        return [
            group for group in self.get_all()
            if group["created_by"] == str(user_id)
        ]

    def update(self, group_id, changes):
        allowed_fields = {
            "name", "description", "currency", "status"
        }

        if not set(changes).issubset(allowed_fields):
            raise ValueError("Invalid group fields.")

        return self.file_manager.update(
            self.file_name, "group_id", group_id, changes
        )

    def delete(self, group_id):
        """Permanently delete a group."""
        return self.file_manager.delete(
            self.file_name, "group_id", group_id
        )
