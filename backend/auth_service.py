import bcrypt
from firebase_service import FirebaseService

import os
from datetime import datetime, timedelta, timezone

import jwt


class AuthService:

    ALGORITHM = "HS256"
    TOKEN_EXPIRE_MINUTES = 60

    @staticmethod
    def get_secret_key():
        secret = os.getenv("JWT_SECRET_KEY")

        if not secret or len(secret) < 32:
            raise RuntimeError(
                "JWT_SECRET_KEY ΔΕΝ ΕΧΕΙ ΡΥΘΜΙΣΤΕΙ ΣΩΣΤΑ"
            )

        return secret

    @classmethod
    def create_access_token(cls, user_id):
        now = datetime.now(timezone.utc)

        payload = {
            "sub": str(user_id),
            "iat": now,
            "exp": now + timedelta(
                minutes=cls.TOKEN_EXPIRE_MINUTES
            )
        }

        return jwt.encode(
            payload,
            cls.get_secret_key(),
            algorithm=cls.ALGORITHM
        )

    @classmethod
    def verify_access_token(cls, token):
        try:
            payload = jwt.decode(
                token,
                cls.get_secret_key(),
                algorithms=[cls.ALGORITHM],
                options={"require": ["sub", "iat", "exp"]}
            )

            return payload["sub"]

        except jwt.InvalidTokenError:
            return None

    @classmethod
    def authenticate_pin(cls, pin):
        if not isinstance(pin, str):
            return None

        if len(pin) != 4 or not pin.isdigit() or not pin.isascii():
            return None

        db = FirebaseService.get_db()

        documents = db.collection("users").stream()

        for document in documents:
            data = document.to_dict() or {}
            pin_hash = data.get("pin_hash")

            if not isinstance(pin_hash, str) or not pin_hash:
                continue

            try:
                valid_pin = bcrypt.checkpw(
                    pin.encode("utf-8"),
                    pin_hash.encode("utf-8")
                )
            except (ValueError, TypeError):
                continue

            if valid_pin:
                return {
                    "id": document.id,
                    "name": data.get("name", ""),
                    "role": data.get("role", "")
                }

        return None


    @classmethod
    def get_user_from_token(cls, token):
        user_id = cls.verify_access_token(token)

        if user_id is None:
            return None

        db = FirebaseService.get_db()

        document = db.collection("users").document(user_id).get()

        if not document.exists:
            return None

        data = document.to_dict() or {}

        role = data.get("role")

        if role not in ("admin", "staff", "reception"):
            return None

        return {
            "id": document.id,
            "name": data.get("name", ""),
            "role": role
        }
