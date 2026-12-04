class Category:
    def __init__(self, category_id, user_id, name, color, is_default):
        self.category_id = int(category_id)
        self.user_id = int(user_id) if user_id else None
        self.name = name
        self.color = color
        self.is_default = is_default == "1"

    def to_dict(self):
        return {
            "category_id": self.category_id,
            "user_id": self.user_id if self.user_id else "",
            "name": self.name,
            "color": self.color,
            "is_default": "1" if self.is_default else "0",
        }

    @staticmethod
    def validate(name, color):
        errors = []

        if name.strip() == "":
            errors.append("Name is required.")
        elif len(name) > 50:
            errors.append("Name can be at most 50 characters.")

        if not (color.startswith("#") and len(color) == 7):
            errors.append("Choose a valid color.")

        return errors