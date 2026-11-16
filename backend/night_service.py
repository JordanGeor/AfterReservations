
from datetime import datetime, date

from firebase_admin import firestore
from firebase_service import FirebaseService


class NightAlreadyExistsError(Exception):
    pass


class NightService:

    @staticmethod
    def list_nights():
        db = FirebaseService.get_db()

        documents = db.collection("nights").stream()

        nights = []

        for document in documents:
            data = document.to_dict() or {}

            nights.append({
                "id": document.id,
                "data": data
            })

        return nights

    @staticmethod
    def create_night(date_string):

        try:
            selected_date = datetime.strptime(
                date_string,
                "%d/%m/%Y"
            ).date()

        except ValueError:
            raise ValueError("ΜΗ ΕΓΚΥΡΗ ΗΜΕΡΟΜΗΝΙΑ")

        if selected_date < date.today():
            raise ValueError(
                "ΔΕΝ ΕΠΙΤΡΕΠΕΤΑΙ ΠΑΛΑΙΟΤΕΡΗ ΗΜΕΡΟΜΗΝΙΑ"
            )

        night_id = selected_date.strftime("%Y-%m-%d")

        db = FirebaseService.get_db()
        night_ref = db.collection("nights").document(night_id)

        @firestore.transactional
        def create_in_transaction(transaction):

            snapshot = night_ref.get(
                transaction=transaction
            )

            if snapshot.exists:
                raise NightAlreadyExistsError(
                    "Η ΒΡΑΔΙΑ ΥΠΑΡΧΕΙ ΗΔΗ"
                )

            night_data = {
                "date": date_string,
                "total_people": 0,
                "position_totals": {},
                "status": "active"
            }

            transaction.set(
                night_ref,
                night_data
            )

            return night_data

        transaction = db.transaction()

        night_data = create_in_transaction(transaction)

        return {
            "id": night_id,
            "data": night_data
        }
