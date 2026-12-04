from core.file_singleton import FileManager
from models.category import Category

FILE = "categories"
ID = "category_id"
EXPENSES_FILE = "expenses"


class CategoryRepository:
    def __init__(self):
        self.files = FileManager()

    def get_for_user(self, user_id):
        categories = []
        for row in self.files.read_all(FILE):
            category = Category(**row)
            if category.is_default or category.user_id == user_id:
                categories.append(category)
        categories.sort(key=lambda c: (not c.is_default, c.name.lower()))
        return categories

    def get_by_id(self, category_id):
        row = self.files.find_by_id(FILE, ID, category_id)
        if row is None:
            return None
        return Category(**row)

    def name_exists(self, user_id, name, ignore_id=None):
        for category in self.get_for_user(user_id):
            if category.category_id == ignore_id:
                continue
            if category.name.lower() == name.strip().lower():
                return True
        return False

    def add(self, user_id, name, color):
        rows = self.files.read_all(FILE)
        new_id = self.files.next_id(FILE, ID)
        rows.append({
            "category_id": new_id,
            "user_id": user_id,
            "name": name.strip(),
            "color": color,
            "is_default": False
        })
        self.files.write_all(FILE, rows)
        return new_id


    def update(self, category_id, name, color):
        changes = {"name": name.strip(), "color": color}
        return self.files.update(FILE, ID, category_id, changes)

    def count_expenses(self, category_id):
        count = 0
        for row in self.files.read_all(EXPENSES_FILE):
            if row.get("category_id") == str(category_id):
                count += 1
        return count

    def move_expenses(self, from_id, to_id):
        rows = self.files.read_all(EXPENSES_FILE)
        changed = False
        for row in rows:
            if row.get("category_id") == str(from_id):
                row["category_id"] = str(to_id)
                changed = True
        if changed:
            self.files.write_all(EXPENSES_FILE, rows)

    def delete(self, category_id):
        return self.files.delete(FILE, ID, category_id)