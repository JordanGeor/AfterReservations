import bcrypt
from google.cloud import firestore
from firebase_service import FirebaseService


class UserService:
    ALLOWED_ROLES = ("admin", "staff", "reception")

    @classmethod
    def get_users(cls):
        db = FirebaseService.get_db()
        users = []
        for document in db.collection("users").stream():
            data = document.to_dict() or {}
            users.append({
                "id": document.id,
                "name": data.get("name", ""),
                "role": data.get("role", ""),
            })
        return sorted(users, key=lambda user: user["name"])

    @staticmethod
    def _validate_pin(pin, required=False):
        if not isinstance(pin, str):
            raise ValueError("INVALID PIN")
        if required or pin:
            if len(pin) != 4 or not pin.isascii() or not pin.isdigit():
                raise ValueError("PIN MUST HAVE 4 DIGITS")

    @staticmethod
    def _ensure_unique_pin(users_ref, pin, excluded_id=None):
        # Existing behavior: uniqueness check is outside the transaction.
        # Concurrent requests using the same new PIN still require a separate
        # uniqueness design if strict global uniqueness is needed.
        for other in users_ref.stream():
            if other.id == excluded_id:
                continue
            data = other.to_dict() or {}
            pin_hash = data.get("pin_hash")
            if isinstance(pin_hash, str) and pin_hash:
                if bcrypt.checkpw(pin.encode("utf-8"), pin_hash.encode("utf-8")):
                    raise ValueError("PIN ALREADY IN USE")

    @staticmethod
    def _admin_count_in_transaction(transaction, users_ref):
        # Every user mutation reads and writes the same guard document.
        # This serializes concurrent UserService mutations, preventing two
        # admin removals from both committing based on a stale count.
        return sum(
            1 for document in users_ref.stream(transaction=transaction)
            if (document.to_dict() or {}).get("role") == "admin"
        )

    @classmethod
    def add_user(cls, name, pin, role):
        if not isinstance(name, str) or not name.strip():
            raise ValueError("ΣΥΜΠΛΗΡΩΣΕ ΟΝΟΜΑ")
        name = name.strip().upper()
        if not isinstance(role, str) or role.lower() not in cls.ALLOWED_ROLES:
            raise ValueError("ΜΗ ΕΓΚΥΡΟΣ ΡΟΛΟΣ")
        role = role.lower()
        if not isinstance(pin, str):
            raise ValueError("ΜΗ ΕΓΚΥΡΟ PIN")
        if len(pin) != 4 or not pin.isascii() or not pin.isdigit():
            raise ValueError("ΤΟ PIN ΠΡΕΠΕΙ ΝΑ ΕΧΕΙ 4 ΨΗΦΙΑ")

        db = FirebaseService.get_db()
        users_ref = db.collection("users")
        cls._ensure_unique_pin(users_ref, pin)
        pin_hash = bcrypt.hashpw(pin.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
        new_ref = users_ref.document()
        guard_ref = db.collection("_internal").document("user_mutations")

        @firestore.transactional
        def execute(transaction):
            guard_ref.get(transaction=transaction)
            # All reads precede writes. This guard is shared by all mutations.
            transaction.set(new_ref, {"name": name, "role": role, "pin_hash": pin_hash})
            transaction.set(guard_ref, {"updated_at": firestore.SERVER_TIMESTAMP})

        execute(db.transaction())
        return {"id": new_ref.id, "name": name, "role": role}

    @classmethod
    def update_user(cls, user_id, name, pin, role, current_user_id):
        if not isinstance(name, str) or not name.strip():
            raise ValueError("NAME IS REQUIRED")
        name = name.strip().upper()
        if not isinstance(role, str) or role.lower() not in cls.ALLOWED_ROLES:
            raise ValueError("INVALID ROLE")
        role = role.lower()
        cls._validate_pin(pin)

        db = FirebaseService.get_db()
        users_ref = db.collection("users")
        document_ref = users_ref.document(user_id)
        guard_ref = db.collection("_internal").document("user_mutations")

        if pin:
            cls._ensure_unique_pin(users_ref, pin, excluded_id=user_id)
        updates = {"name": name, "role": role}
        if pin:
            updates["pin_hash"] = bcrypt.hashpw(
                pin.encode("utf-8"), bcrypt.gensalt()
            ).decode("utf-8")

        @firestore.transactional
        def execute(transaction):
            guard_ref.get(transaction=transaction)
            document = document_ref.get(transaction=transaction)
            if not document.exists:
                raise ValueError("USER NOT FOUND")
            existing = document.to_dict() or {}
            if user_id == current_user_id and role != "admin":
                raise ValueError("CANNOT REMOVE YOUR OWN ADMIN ROLE")
            if existing.get("role") == "admin" and role != "admin":
                if cls._admin_count_in_transaction(transaction, users_ref) <= 1:
                    raise ValueError("CANNOT REMOVE LAST ADMIN")
            transaction.update(document_ref, updates)
            transaction.set(guard_ref, {"updated_at": firestore.SERVER_TIMESTAMP})

        execute(db.transaction())
        return {"id": user_id, "name": name, "role": role}

    @classmethod
    def delete_user(cls, user_id, current_user_id):
        db = FirebaseService.get_db()
        users_ref = db.collection("users")
        document_ref = users_ref.document(user_id)
        guard_ref = db.collection("_internal").document("user_mutations")

        @firestore.transactional
        def execute(transaction):
            guard_ref.get(transaction=transaction)
            document = document_ref.get(transaction=transaction)
            if not document.exists:
                raise ValueError("USER NOT FOUND")
            if user_id == current_user_id:
                raise ValueError("CANNOT DELETE YOURSELF")
            data = document.to_dict() or {}
            if data.get("role") == "admin":
                if cls._admin_count_in_transaction(transaction, users_ref) <= 1:
                    raise ValueError("CANNOT DELETE LAST ADMIN")
            transaction.delete(document_ref)
            transaction.set(guard_ref, {"updated_at": firestore.SERVER_TIMESTAMP})

        execute(db.transaction())
        return {"id": user_id, "deleted": True}
