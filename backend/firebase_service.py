
import os
import json

import firebase_admin
from firebase_admin import credentials, firestore


class FirebaseService:
    _db = None

    @classmethod
    def get_db(cls):
        if cls._db is not None:
            return cls._db

        environment = os.environ.get(
            "AFTER_ENV", ""
        ).strip().lower()

        emulator_host = os.environ.get(
            "FIRESTORE_EMULATOR_HOST"
        )

        if environment not in ("test", "production"):
            raise RuntimeError(
                "AFTER_ENV MUST BE test OR production"
            )

        if environment == "test":
            if emulator_host != "127.0.0.1:8080":
                raise RuntimeError(
                    "TEST MODE REQUIRES FIRESTORE EMULATOR"
                )

            if os.environ.get(
                "GOOGLE_CLOUD_PROJECT"
            ) != "demo-afterreservations":
                raise RuntimeError(
                    "UNEXPECTED TEST PROJECT"
                )

        if environment == "production" and emulator_host:
            raise RuntimeError(
                "PRODUCTION MODE CANNOT USE EMULATOR"
            )

        if emulator_host:
            from google.auth.credentials import AnonymousCredentials
            from google.cloud import firestore as google_firestore

            if emulator_host != "127.0.0.1:8080":
                raise RuntimeError(
                    "Μη αναμενόμενη διεύθυνση Firestore Emulator"
                )

            cls._db = google_firestore.Client(
                project="demo-afterreservations",
                credentials=AnonymousCredentials(),
                database="(default)"
            )

            return cls._db

        # Κανονική σύνδεση με την πραγματική Firestore.

        firebase_credentials_json = os.environ.get(
            "FIREBASE_SERVICE_ACCOUNT_JSON"
        )

        if firebase_credentials_json:
            try:
                firebase_credentials_data = json.loads(
                    firebase_credentials_json
                )
            except (json.JSONDecodeError, TypeError) as error:
                raise RuntimeError(
                    "INVALID FIREBASE SERVICE ACCOUNT JSON"
                ) from error

            if not isinstance(firebase_credentials_data, dict):
                raise RuntimeError(
                    "INVALID FIREBASE SERVICE ACCOUNT FORMAT"
                )

            firebase_credential = credentials.Certificate(
                firebase_credentials_data
            )

        else:
            key_path = os.path.abspath(
                os.path.join(
                    os.path.dirname(__file__),
                    "..",
                    "secrets",
                    "firebase-admin-key.json"
                )
            )

            if not os.path.isfile(key_path):
                raise FileNotFoundError(
                    "ΔΕΝ ΒΡΕΘΗΚΕ ΤΟ FIREBASE KEY"
                )

            firebase_credential = credentials.Certificate(
                key_path
            )

        if not firebase_admin._apps:
            firebase_admin.initialize_app(
                firebase_credential
            )

        cls._db = firestore.client(
            database_id="default"
        )

        return cls._db
