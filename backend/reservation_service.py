import random
import time
from google.api_core.exceptions import Aborted
from firebase_service import FirebaseService
from position_service import PositionService
from google.cloud import firestore
from google.cloud.firestore import transactional


class ReservationService:

    @staticmethod
    def list_reservations(night_id):
        db = FirebaseService.get_db()

        night_ref = db.collection("nights").document(night_id)

        if not night_ref.get().exists:
            return None

        documents = night_ref.collection("reservations").stream()

        reservations = []

        for document in documents:
            data = document.to_dict() or {}

            reservations.append({
                "id": document.id,
                "data": data
            })

        return reservations



    @staticmethod
    def create_reservation(
        night_id,
        name,
        people,
        position,
        position_note=""
    ):
        from capacity_service import CapacityService


        if (
            not isinstance(people, int)
            or isinstance(people, bool)
            or people < 1
        ):
            raise ValueError("ΜΗ ΕΓΚΥΡΟΣ ΑΡΙΘΜΟΣ ΑΤΟΜΩΝ")

        if not isinstance(name, str) or not name.strip():
            raise ValueError("ΜΗ ΕΓΚΥΡΟ ΟΝΟΜΑ")

        if not isinstance(position, str) or not position.strip():
            raise ValueError("ΜΗ ΕΓΚΥΡΗ ΘΕΣΗ")

        if not isinstance(position_note, str):
            raise ValueError("ΜΗ ΕΓΚΥΡΗ ΣΗΜΕΙΩΣΗ ΠΟΣΤΟΥ")

        position_note = position_note.strip().upper()

        if len(position_note) > 200:
            raise ValueError("Η ΣΗΜΕΙΩΣΗ ΕΙΝΑΙ ΠΟΛΥ ΜΕΓΑΛΗ")

        db = FirebaseService.get_db()

        position_data = PositionService.get_position_by_name(
            position
        )

        if position_data is None:
            raise ValueError("Η ΘΕΣΗ ΔΕΝ ΒΡΕΘΗΚΕ")

        night_ref = db.collection("nights").document(night_id)
        settings_ref = db.collection("settings").document("venue")

        position_ref = db.collection("positions").document(
            position_data["id"]
        )

        reservation_ref = night_ref.collection(
            "reservations"
        ).document()

        @transactional
        def save_reservation(transaction):
            night_data = ReservationService.get_night_in_transaction(
                transaction, night_ref
            )

            settings = CapacityService.get_settings_in_transaction(
                transaction, settings_ref
            )

            current_position = (
                PositionService.get_position_in_transaction(
                    transaction, position_ref
                )
            )


            if night_data is None:
                raise ValueError("Η ΒΡΑΔΙΑ ΔΕΝ ΒΡΕΘΗΚΕ")

            if night_data["status"] != "active":
                raise ValueError("Η ΒΡΑΔΙΑ ΔΕΝ ΕΙΝΑΙ ΕΝΕΡΓΗ")


            if settings is None:
                raise ValueError("ΔΕΝ ΒΡΕΘΗΚΑΝ ΡΥΘΜΙΣΕΙΣ")

            if current_position is None:
                raise ValueError("Η ΘΕΣΗ ΔΕΝ ΕΙΝΑΙ ΔΙΑΘΕΣΙΜΗ")

            if (
                current_position["name"].strip().upper()
                != position.strip().upper()
            ):
                raise ValueError("Η ΘΕΣΗ ΕΧΕΙ ΑΛΛΑΞΕΙ")

            new_totals = ReservationService.calculate_new_totals(
                night_data,
                current_position["id"],
                people
            )

            new_total_people = new_totals["total_people"]

            new_position_people = new_totals[
                "position_totals"
            ][current_position["id"]]

            capacity_check = CapacityService.evaluate_capacity(
                new_total_people,
                new_position_people,
                settings["total_capacity"],
                current_position["capacity"],
                settings["hard_limit"],
                settings["warning_percentage"]
            )

            if not capacity_check["allowed"]:
                raise ValueError("ΥΠΕΡΒΑΣΗ ΧΩΡΗΤΙΚΟΤΗΤΑΣ")

            reservation_data = {
                "name": name.strip().upper(),
                "people": people,
                "position": current_position["name"],
                "position_id": current_position["id"],
                "position_note": position_note,
                "arrived_people": 0
            }

            transaction.set(
                reservation_ref,
                reservation_data
            )

            transaction.update(
                night_ref,
                new_totals
            )

            return {
                "id": reservation_ref.id,
                "data": reservation_data,
                "capacity": capacity_check
            }

        max_retries = 3

        for attempt in range(max_retries):
            try:
                transaction = db.transaction()
                return save_reservation(transaction)

            except ValueError as error:
                if not isinstance(error.__cause__, Aborted):
                    raise

                if attempt == max_retries - 1:
                    raise

                delay = min(0.2 * (2 ** attempt), 1.0)
                delay += random.uniform(0, 0.1)
                time.sleep(delay)


    @staticmethod
    def get_night_in_transaction(transaction, night_ref):
        snapshot = night_ref.get(transaction=transaction)

        if not snapshot.exists:
            return None

        data = snapshot.to_dict() or {}

        return {
            "total_people": data.get("total_people", 0),
            "position_totals": data.get("position_totals", {}),
            "status": data.get("status", "active")
        }


    @staticmethod
    def calculate_new_totals(night_data, position_id, people):
        total_people = night_data["total_people"]
        position_totals = night_data["position_totals"]

        new_total_people = total_people + people

        new_position_totals = position_totals.copy()

        current_position_people = new_position_totals.get(
            position_id, 0
        )

        new_position_totals[position_id] = (
            current_position_people + people
        )

        return {
            "total_people": new_total_people,
            "position_totals": new_position_totals
        }


    @staticmethod
    def update_reservation(
        night_id, reservation_id, name, people,
        position, position_note=""
    ):
        from capacity_service import CapacityService

        db = FirebaseService.get_db()
        selected = PositionService.get_position_by_name(position)

        if selected is None:
            raise ValueError("Η ΘΕΣΗ ΔΕΝ ΒΡΕΘΗΚΕ")

        night_ref = db.collection("nights").document(night_id)
        reservation_ref = night_ref.collection(
            "reservations"
        ).document(reservation_id)
        settings_ref = db.collection("settings").document("venue")
        position_ref = db.collection("positions").document(selected["id"])

        @firestore.transactional
        def execute(transaction):
            night_snap = night_ref.get(transaction=transaction)
            reservation_snap = reservation_ref.get(transaction=transaction)
            settings_snap = settings_ref.get(transaction=transaction)
            position_snap = position_ref.get(transaction=transaction)

            if not night_snap.exists or not reservation_snap.exists:
                raise ValueError("Η ΚΡΑΤΗΣΗ Ή Η ΒΡΑΔΙΑ ΔΕΝ ΒΡΕΘΗΚΕ")

            night = night_snap.to_dict() or {}
            old = reservation_snap.to_dict() or {}
            settings = settings_snap.to_dict() if settings_snap.exists else None
            target = position_snap.to_dict() if position_snap.exists else None

            if night.get("status", "active") != "active":
                raise ValueError("Η ΒΡΑΔΙΑ ΔΕΝ ΕΙΝΑΙ ΕΝΕΡΓΗ")

            if settings is None:
                raise ValueError("ΔΕΝ ΒΡΕΘΗΚΑΝ ΡΥΘΜΙΣΕΙΣ")

            if not target or target.get("status", "active") != "active":
                raise ValueError("Η ΘΕΣΗ ΔΕΝ ΕΙΝΑΙ ΔΙΑΘΕΣΙΜΗ")

            target_name = target.get("name", "").strip().upper()
            if target_name != position.strip().upper():
                raise ValueError("Η ΘΕΣΗ ΕΧΕΙ ΑΛΛΑΞΕΙ")

            old_people = old.get("people", 0)
            old_position_id = old.get("position_id")
            arrived = old.get("arrived_people", 0)

            if not old_position_id:
                raise ValueError("ΛΕΙΠΕΙ ΤΟ ΠΑΛΙΟ POSITION ID")

            if people < arrived:
                raise ValueError("ΤΑ ΑΤΟΜΑ ΕΙΝΑΙ ΛΙΓΟΤΕΡΑ ΑΠΟ ΤΙΣ ΑΦΙΞΕΙΣ")

            totals = dict(night.get("position_totals", {}))
            current_total = night.get("total_people", 0)

            if (
                current_total < old_people
                or totals.get(old_position_id, 0) < old_people
            ):
                raise ValueError("ΑΣΥΜΦΩΝΙΑ ΜΕΤΡΗΤΩΝ ΒΡΑΔΙΑΣ")

            new_total = current_total - old_people + people

            totals[old_position_id] -= old_people
            totals[selected["id"]] = totals.get(selected["id"], 0) + people

            new_position_total = totals[selected["id"]]

            capacity = CapacityService.evaluate_capacity(
                new_total,
                new_position_total,
                settings.get("total_capacity", 0),
                target.get("capacity", 0),
                settings.get("hard_limit", False),
                settings.get("warning_percentage", 90)
            )

            if not capacity["allowed"]:
                raise ValueError("ΥΠΕΡΒΑΣΗ ΧΩΡΗΤΙΚΟΤΗΤΑΣ")

            changes = {
                "name": name.strip().upper(),
                "people": people,
                "position": target_name,
                "position_id": selected["id"],
                "position_note": position_note.strip().upper()
            }

            transaction.update(reservation_ref, changes)
            transaction.update(night_ref, {
                "total_people": new_total,
                "position_totals": totals
            })

            return {
                "id": reservation_id,
                "data": {**old, **changes},
                "capacity": capacity
            }

        return execute(db.transaction())

    @staticmethod
    def cancel_reservation(night_id, reservation_id):
        db = FirebaseService.get_db()

        night_ref = db.collection("nights").document(night_id)
        reservation_ref = night_ref.collection(
            "reservations"
        ).document(reservation_id)

        @firestore.transactional
        def execute(transaction):
            night_snap = night_ref.get(transaction=transaction)
            reservation_snap = reservation_ref.get(transaction=transaction)

            if not night_snap.exists or not reservation_snap.exists:
                raise ValueError("Η ΚΡΑΤΗΣΗ Ή Η ΒΡΑΔΙΑ ΔΕΝ ΒΡΕΘΗΚΕ")

            night = night_snap.to_dict() or {}
            reservation = reservation_snap.to_dict() or {}

            if night.get("status", "active") != "active":
                raise ValueError("Η ΒΡΑΔΙΑ ΔΕΝ ΕΙΝΑΙ ΕΝΕΡΓΗ")


            people = reservation.get("people", 0)
            position_id = reservation.get("position_id")

            if (
                not isinstance(people, int)
                or isinstance(people, bool)
                or people < 1
            ):
                raise ValueError(
                    "ΜΗ ΕΓΚΥΡΟΣ ΑΡΙΘΜΟΣ ΑΤΟΜΩΝ ΣΤΗΝ ΚΡΑΤΗΣΗ"
                )


            if not position_id:
                raise ValueError("ΛΕΙΠΕΙ ΤΟ POSITION ID")

            total = night.get("total_people", 0)
            totals = dict(night.get("position_totals", {}))

            if total < people or totals.get(position_id, 0) < people:
                raise ValueError("ΑΣΥΜΦΩΝΙΑ ΜΕΤΡΗΤΩΝ ΒΡΑΔΙΑΣ")

            totals[position_id] -= people

            transaction.delete(reservation_ref)
            transaction.update(night_ref, {
                "total_people": total - people,
                "position_totals": totals
            })

            return {"deleted": True, "id": reservation_id}

        return execute(db.transaction())

    @staticmethod

    def check_in(night_id, reservation_id, amount):
        if (
            not isinstance(amount, int)
            or isinstance(amount, bool)
            or amount < 1
        ):
            raise ValueError("ΜΗ ΕΓΚΥΡΟΣ ΑΡΙΘΜΟΣ ΑΦΙΞΕΩΝ")

        db = FirebaseService.get_db()


        night_ref = db.collection("nights").document(night_id)
        reservation_ref = night_ref.collection(
            "reservations"
        ).document(reservation_id)

        @firestore.transactional
        def execute(transaction):
            night_snap = night_ref.get(transaction=transaction)
            reservation_snap = reservation_ref.get(transaction=transaction)

            if not night_snap.exists or not reservation_snap.exists:
                raise ValueError("Η ΚΡΑΤΗΣΗ Ή Η ΒΡΑΔΙΑ ΔΕΝ ΒΡΕΘΗΚΕ")

            night = night_snap.to_dict() or {}
            reservation = reservation_snap.to_dict() or {}

            if night.get("status", "active") != "active":
                raise ValueError("Η ΒΡΑΔΙΑ ΔΕΝ ΕΙΝΑΙ ΕΝΕΡΓΗ")


            people = reservation.get("people", 0)
            arrived = reservation.get("arrived_people", 0)

            if (
                not isinstance(people, int)
                or isinstance(people, bool)
                or people < 1
            ):
                raise ValueError(
                    "ΜΗ ΕΓΚΥΡΟΣ ΑΡΙΘΜΟΣ ΑΤΟΜΩΝ ΣΤΗΝ ΚΡΑΤΗΣΗ"
                )

            if (
                not isinstance(arrived, int)
                or isinstance(arrived, bool)
                or arrived < 0
                or arrived > people
            ):
                raise ValueError(
                    "ΜΗ ΕΓΚΥΡΟΣ ΑΡΙΘΜΟΣ ΑΦΙΞΕΩΝ ΣΤΗΝ ΚΡΑΤΗΣΗ"
                )

            new_arrived = arrived + amount


            if new_arrived > people:
                raise ValueError("ΟΙ ΑΦΙΞΕΙΣ ΞΕΠΕΡΝΟΥΝ ΤΗΝ ΚΡΑΤΗΣΗ")

            transaction.update(reservation_ref, {
                "arrived_people": new_arrived
            })

            return {
                "id": reservation_id,
                "people": people,
                "arrived_people": new_arrived,
                "remaining": people - new_arrived
            }

        return execute(db.transaction())
