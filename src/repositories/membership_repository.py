
"""Repository for managing group memberships."""

from core.file_singleton import FileManager


class MembershipRepository:

    def __init__(self):
        self.file_manager = FileManager()
        self.file_name = "memberships"

    def create(self, user_id, group_id, role="member", joined_at=None):
        if self.is_member(user_id, group_id):
            raise ValueError("User is already a member of this group.")

        if self.count_by_group(group_id) >= 20:
            raise ValueError("Group has reached its maximum of 20 members.")

        membership = {
            "user_id": user_id,
            "group_id": group_id,
            "role": role,
            "joined_at": joined_at or ""
        }

        return self.file_manager.insert(
            self.file_name, "membership_id", membership
        )

    def get_by_id(self, membership_id):
        return self.file_manager.find_by_id(
            self.file_name, "membership_id", membership_id
        )

    def get_by_group(self, group_id):
        return [
            row for row in self.file_manager.read_all(self.file_name)
            if row["group_id"] == str(group_id)
        ]

    def get_by_user(self, user_id):
        return [
            row for row in self.file_manager.read_all(self.file_name)
            if row["user_id"] == str(user_id)
        ]

    def count_by_group(self, group_id):
        return len(self.get_by_group(group_id))

    def is_member(self, user_id, group_id):
        return any(
            row["user_id"] == str(user_id)
            for row in self.get_by_group(group_id)
        )

    def update_role(self, membership_id, role):
        if role not in ("admin", "member"):
            raise ValueError("Role must be admin or member.")

        return self.file_manager.update(
            self.file_name,
            "membership_id",
            membership_id,
            {"role": role}
        )

    def delete(self, membership_id):
        return self.file_manager.delete(
            self.file_name, "membership_id", membership_id
        )

    def delete_by_group(self, group_id):
        """Delete all memberships belonging to a group."""
        rows = self.file_manager.read_all(self.file_name)

        kept_rows = [
            row for row in rows
            if row["group_id"] != str(group_id)
        ]

        deleted_count = len(rows) - len(kept_rows)

        if deleted_count:
            self.file_manager.write_all(self.file_name, kept_rows)

        return deleted_count
