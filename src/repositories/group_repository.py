
"""Repository for managing groups."""

from core.file_singleton import FileManager


class GroupRepository:

    def __init__(self):
        self.file_manager = FileManager()
        self.file_name = "groups"

    def create(self, name, description, currency, created_by, created_at):
        """Create a new group and return its ID."""

        group = {
            "name": name,
            "description": description,
            "currency": currency,
            "status": "active",
            "created_by": created_by,
            "created_at": created_at
        }

        return self.file_manager.insert(
            self.file_name,
            "group_id",
            group
        )

    def get_by_id(self, group_id):
        """Find a group by its ID."""

        return self.file_manager.find_by_id(
            self.file_name,
            "group_id",
            group_id
        )

    def get_all(self):
        """Return all groups."""

        return self.file_manager.read_all(self.file_name)

    def get_by_creator(self, user_id):
        """Return groups created by a specific user."""

        groups = self.get_all()

        return [
            group for group in groups
            if group["created_by"] == str(user_id)
        ]

    def update(self, group_id, changes):
        """Update group information."""

        allowed_fields = {
            "name",
            "description",
            "currency",
            "status"
        }

        if not set(changes).issubset(allowed_fields):
            raise ValueError("Invalid group fields.")

        return self.file_manager.update(
            self.file_name,
            "group_id",
            group_id,
            changes
        )
