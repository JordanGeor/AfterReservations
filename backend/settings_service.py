
from firebase_service import FirebaseService


class SettingsService:

    DOCUMENT_ID = "venue"

    DEFAULT_SETTINGS = {
        "total_capacity": 0,
        "warning_percentage": 90,
        "hard_limit": False,
        "history_retention_days": 7
    }

    @classmethod
    def get_settings(cls):
        db = FirebaseService.get_db()

        document = (
            db.collection("settings")
            .document(cls.DOCUMENT_ID)
        )

        snapshot = document.get()

        if not snapshot.exists:
            return cls.DEFAULT_SETTINGS.copy()

        stored_settings = snapshot.to_dict() or {}

        return {
            **cls.DEFAULT_SETTINGS,
            **stored_settings
        }


    @classmethod
    def update_settings(cls, updates):
        allowed_fields = {
            "total_capacity",
            "warning_percentage",
            "hard_limit",
            "history_retention_days"
        }

        if not updates:
            raise ValueError(
                "Δεν δόθηκαν ρυθμίσεις για ενημέρωση."
            )

        if not set(updates).issubset(allowed_fields):
            raise ValueError(
                "Μη επιτρεπόμενο πεδίο ρυθμίσεων."
            )

        db = FirebaseService.get_db()

        document = (
            db.collection("settings")
            .document(cls.DOCUMENT_ID)
        )

        document.set(updates, merge=True)

        return cls.get_settings()
