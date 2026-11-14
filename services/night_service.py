from datetime import datetime


from models.night import Night

from services.reservation_service import ReservationService
from datetime import datetime, timedelta, timezone
import uuid


class NightService:

    _nights = {}

    
    @classmethod
    def load_nights(cls, api_client=None):
        if api_client is None:
            raise ValueError("ΑΠΑΙΤΕΙΤΑΙ API CLIENT")

        response = api_client.get_nights()
        night_items = response.get("nights", [])

        loaded_nights = {}

        for item in night_items:
            data = item.get("data", {})

            night_status = data.get("status", "active")

            if night_status in ("deleting", "recovering"):
                continue

            date = data.get("date", "")
            night_id = item.get("id")

            if not date or not night_id:
                continue

            night = Night(
                date=date,
                night_id=night_id
            )

            ReservationService.load_reservations(
                night,
                api_client=api_client
            )

            loaded_nights[date] = night

        cls._nights = loaded_nights


    @classmethod
    def get_deleting_nights(cls):

        db = FirebaseService.get_db()

        documents = (
            db.collection("nights")
            .where("status", "in", ["deleting", "recovering"])
            .stream()
        )

        deleting_nights = []

        for document in documents:

            data = document.to_dict()

            deleting_nights.append({
                "id": document.id,
                "date": data.get("date", "")
            })

        return deleting_nights

    @classmethod
    def get_deleting_night_by_id(cls, night_id):

        db = FirebaseService.get_db()

        night_ref = (
            db.collection("nights")
            .document(night_id)
        )

        snapshot = night_ref.get()

        if not snapshot.exists:
            return None

        data = snapshot.to_dict()

        if data.get("status") not in ("deleting", "recovering"):
            return None

        return {
            "id": snapshot.id,
            "date": data.get("date", "")
        }

    @classmethod
    def acquire_deletion_recovery_lock(cls, night_id):

        db = FirebaseService.get_db()

        night_ref = (
            db.collection("nights")
            .document(night_id)
        )

        owner_id = str(uuid.uuid4())

        @firestore.transactional
        def acquire_in_transaction(transaction):

            snapshot = night_ref.get(
                transaction=transaction
            )

            if not snapshot.exists:
                return False

            data = snapshot.to_dict()

            status = data.get(
                "status",
                "active"
            )

            now = datetime.now(timezone.utc)

            if status == "recovering":

                expires_at = data.get(
                    "recovery_lock_expires_at"
                )

                if expires_at is None:
                    return False

                if expires_at > now:
                    return False

            elif status != "deleting":
                return False

            transaction.update(
                night_ref,
                {
                    "status": "recovering",
                    "recovery_owner": owner_id,
                    "recovery_lock_expires_at": (
                        now + timedelta(minutes=5)
                    )
                }
            )

            return True

        transaction = db.transaction()

        acquired = acquire_in_transaction(
            transaction
        )

        if not acquired:
            return None

        return owner_id

    @classmethod
    def owns_deletion_recovery_lock(cls, night_id, owner_id):

        db = FirebaseService.get_db()

        night_ref = (
            db.collection("nights")
            .document(night_id)
        )

        snapshot = night_ref.get()

        if not snapshot.exists:
            return False

        data = snapshot.to_dict()

        if data.get("status") != "recovering":
            return False

        if data.get("recovery_owner") != owner_id:
            return False

        expires_at = data.get(
            "recovery_lock_expires_at"
        )

        if expires_at is None:
            return False

        now = datetime.now(timezone.utc)

        return expires_at > now

    @classmethod
    def renew_deletion_recovery_lock(cls, night_id, owner_id):

        db = FirebaseService.get_db()

        night_ref = (
            db.collection("nights")
            .document(night_id)
        )

        @firestore.transactional
        def renew_in_transaction(transaction):

            snapshot = night_ref.get(
                transaction=transaction
            )

            if not snapshot.exists:
                return False

            data = snapshot.to_dict()

            if data.get("status") != "recovering":
                return False

            if data.get("recovery_owner") != owner_id:
                return False

            expires_at = data.get(
                "recovery_lock_expires_at"
            )

            if expires_at is None:
                return False

            now = datetime.now(timezone.utc)

            if expires_at <= now:
                return False

            transaction.update(
                night_ref,
                {
                    "recovery_lock_expires_at": (
                        now + timedelta(minutes=5)
                    )
                }
            )

            return True

        transaction = db.transaction()

        return renew_in_transaction(transaction)

    @classmethod
    def resume_night_deletion(cls, night_id):

        night_data = cls.get_deleting_night_by_id(
            night_id
        )

        if night_data is None:
            return False

        owner_id = cls.acquire_deletion_recovery_lock(
            night_id
        )

        if owner_id is None:
            return False

        db = FirebaseService.get_db()

        night_ref = (
            db.collection("nights")
            .document(night_id)
        )

        reservations_ref = (
            night_ref.collection("reservations")
        )

        while True:

            lock_renewed = cls.renew_deletion_recovery_lock(
                night_id,
                owner_id
            )

            if not lock_renewed:
                return False

            reservations = list(
                reservations_ref
                .limit(400)
                .stream()
            )

            if not reservations:
                break

            @firestore.transactional
            def delete_reservation_batch(transaction):

                snapshot = night_ref.get(
                    transaction=transaction
                )

                if not snapshot.exists:
                    return False

                data = snapshot.to_dict()

                if data.get("status") != "recovering":
                    return False

                if data.get("recovery_owner") != owner_id:
                    return False

                expires_at = data.get(
                    "recovery_lock_expires_at"
                )

                if expires_at is None:
                    return False

                if expires_at <= datetime.now(timezone.utc):
                    return False

                for reservation in reservations:
                    transaction.delete(
                        reservation.reference
                    )

                return True


            transaction = db.transaction()

            deleted = delete_reservation_batch(
                transaction
            )

            if not deleted:
                return False

        @firestore.transactional
        def finalize_deletion(transaction):

            snapshot = night_ref.get(
                transaction=transaction
            )

            if not snapshot.exists:
                return False

            data = snapshot.to_dict()

            if data.get("status") != "recovering":
                return False

            if data.get("recovery_owner") != owner_id:
                return False

            expires_at = data.get(
                "recovery_lock_expires_at"
            )

            if expires_at is None:
                return False

            if expires_at <= datetime.now(timezone.utc):
                return False

            transaction.delete(night_ref)

            return True

        remaining_reservations = list(
            reservations_ref.limit(1).stream()
        )

        if remaining_reservations:
            return False

        transaction = db.transaction()

        deleted = finalize_deletion(transaction)

        if not deleted:
            return False

        date = night_data["date"]

        cls._nights.pop(date, None)

        return True

    @classmethod
    def create_night(cls, date):

        try:
            parsed_date = datetime.strptime(
                date,
                "%d/%m/%Y"
            )
        except ValueError:
            return None

        night_id = parsed_date.strftime(
            "%Y-%m-%d"
        )

        db = FirebaseService.get_db()

        night_ref = (
            db.collection("nights")
            .document(night_id)
        )

        transaction = db.transaction()

        @firestore.transactional
        def create_in_transaction(
            transaction
        ):

            snapshot = night_ref.get(
                transaction=transaction
            )

            if snapshot.exists:
                return False

            transaction.set(
                night_ref,
                {
                    "date": date,
                    "total_people": 0,
                    "position_totals": {}
                }
            )

            return True

        created = create_in_transaction(
            transaction
        )

        if not created:
            return None

        night = Night(
            date=date,
            night_id=night_id
        )

        cls._nights[date] = night

        return night

    @classmethod
    def get_night(cls, date):
        return cls._nights.get(date)

    @classmethod
    def get_nights(cls):
        return sorted(
            cls._nights.values(),
            key=lambda night: datetime.strptime(
                night.date,
                "%d/%m/%Y"
            ),
            reverse=True
        )

    @classmethod
    def night_exists(cls, date):
        return date in cls._nights

    @classmethod
    def delete_night(cls, date):

        night = cls._nights.get(date)

        if night is None:
            return False

        db = FirebaseService.get_db()

        night_ref = (
            db.collection("nights")
            .document(night.id)
        )

        owner_id = str(uuid.uuid4())

        transaction = db.transaction()

        @firestore.transactional
        def lock_night(transaction):

            night_snapshot = night_ref.get(
                transaction=transaction
            )

            if not night_snapshot.exists:
                return False

            night_data = night_snapshot.to_dict()

            night_status = night_data.get(
                "status",
                "active"
            )

            if night_status == "deleting":
                return False

            if night_status != "active":
                return False

            transaction.update(
                night_ref,
                {
                    "status": "recovering",
                    "recovery_owner": owner_id,
                    "recovery_lock_expires_at": (
                        datetime.now(timezone.utc)
                        + timedelta(minutes=5)
                    )
                }
            )
            return True

        locked = lock_night(transaction)

        if not locked:
            return False

        reservations_ref = (
            night_ref.collection("reservations")
        )

        while True:

            lock_renewed = cls.renew_deletion_recovery_lock(
                night.id,
                owner_id
            )

            if not lock_renewed:
                return False

            reservations = list(
                reservations_ref
                .limit(400)
                .stream()
            )

            if not reservations:
                break

            @firestore.transactional
            def delete_reservation_batch(transaction):

                snapshot = night_ref.get(
                    transaction=transaction
                )

                if not snapshot.exists:
                    return False

                data = snapshot.to_dict()

                if data.get("status") != "recovering":
                    return False

                if data.get("recovery_owner") != owner_id:
                    return False

                expires_at = data.get(
                    "recovery_lock_expires_at"
                )

                if (
                    expires_at is None
                    or expires_at <= datetime.now(timezone.utc)
                ):
                    return False

                for reservation in reservations:
                    transaction.delete(reservation.reference)

                return True


            transaction = db.transaction()

            deleted = delete_reservation_batch(transaction)

            if not deleted:
                return False

        remaining_reservations = list(
            reservations_ref.limit(1).stream()
        )

        if remaining_reservations:
            return False

        @firestore.transactional
        def finalize_deletion(transaction):

            snapshot = night_ref.get(
                transaction=transaction
            )

            if not snapshot.exists:
                return False

            data = snapshot.to_dict()

            if data.get("status") != "recovering":
                return False

            if data.get("recovery_owner") != owner_id:
                return False

            expires_at = data.get(
                "recovery_lock_expires_at"
            )

            if (
                expires_at is None
                or expires_at <= datetime.now(timezone.utc)
            ):
                return False

            transaction.delete(night_ref)

            return True


        transaction = db.transaction()

        deleted = finalize_deletion(transaction)

        if not deleted:
            return False

        cls._nights.pop(date, None)

        return True
