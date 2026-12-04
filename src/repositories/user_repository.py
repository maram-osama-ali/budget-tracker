
from core.file_singleton import FileManager


class UserRepository:

    def __init__(self):
        self.file_manager = FileManager()

    def get_all(self):
        return self.file_manager.read_all("users")

    def get_by_id(self, user_id):
        return self.file_manager.find_by_id(
            "users", "user_id", user_id
        )

    def get_by_email(self, email):
        users = self.get_all()

        for user in users:
            if user["email"].lower() == email.lower():
                return user

        return None

    def create(self, user_data):
        return self.file_manager.insert(
            "users", "user_id", user_data
        )

    def update(self, user_id, changes):
        return self.file_manager.update(
            "users", "user_id", user_id, changes
        )
