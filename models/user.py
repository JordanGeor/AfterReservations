class User:
    def __init__(
        self,
        name,
        pin,
        role,
        user_id=None
    ):
        self.id = user_id
        self.name = name.upper()
        self.pin = pin
        self.role = role.lower()

    @property
    def role_display(self):
        roles = {
            "admin": "ADMIN",
            "staff": "STAFF",
            "reception": "RECEPTION"
        }

        return roles.get(
            self.role,
            self.role.upper()
        )