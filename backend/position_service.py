import uuid
from firebase_admin import firestore
from firebase_service import FirebaseService


class PositionService:


    @staticmethod
    def get_positions():
        db = FirebaseService.get_db()

        documents = db.collection("positions").stream()

        positions = []

        for document in documents:
            data = document.to_dict() or {}

            if data.get("status", "active") != "active":
                continue

            positions.append({
                "id": document.id,
                "name": data.get("name", ""),
                "capacity": data.get("capacity", 0)
            })

        return sorted(
            positions,
            key=lambda position: position["name"]
        )


    @staticmethod
    def get_position_by_name(name):
        db = FirebaseService.get_db()

        normalized_name = name.strip().upper()

        documents = db.collection("positions").stream()

        for document in documents:
            data = document.to_dict() or {}

            position_name = data.get("name", "").strip().upper()

            if position_name != normalized_name:
                continue

            if data.get("status", "active") != "active":
                return None

            return {
                "id": document.id,
                "name": data.get("name"),
                "capacity": data.get("capacity", 0)
            }

        return None


    @staticmethod
    def get_position_by_id(position_id):
        db = FirebaseService.get_db()

        document = db.collection("positions").document(position_id).get()

        if not document.exists:
            return None

        data = document.to_dict() or {}

        if data.get("status", "active") != "active":
            return None

        return {
            "id": document.id,
            "name": data.get("name", ""),
            "capacity": data.get("capacity", 0)
        }


    @staticmethod
    def get_position_in_transaction(transaction, position_ref):
        snapshot = position_ref.get(transaction=transaction)

        if not snapshot.exists:
            return None

        data = snapshot.to_dict() or {}

        if data.get("status", "active") != "active":
            return None

        return {
            "id": snapshot.id,
            "name": data.get("name", ""),
            "capacity": data.get("capacity", 0)
        }

    @staticmethod
    def update_position_capacity(position_id, capacity):
        if type(capacity) is not int or capacity < 0:
            raise ValueError("ΜΗ ΕΓΚΥΡΗ ΧΩΡΗΤΙΚΟΤΗΤΑ")

        db = FirebaseService.get_db()

        position_ref = db.collection("positions").document(position_id)
        position_doc = position_ref.get()

        if not position_doc.exists:
            return None

        position_data = position_doc.to_dict() or {}

        if position_data.get("status", "active") != "active":
            return None

        position_ref.update({
            "capacity": capacity
        })

        return {
            "id": position_id,
            "name": position_data.get("name", ""),
            "capacity": capacity
        }

    @staticmethod
    def delete_position(position_id):
        db = FirebaseService.get_db()
        position_ref = db.collection("positions").document(position_id)
        deletion_id = str(uuid.uuid4())

        @firestore.transactional
        def lock_position(transaction):
            snapshot = position_ref.get(transaction=transaction)

            if not snapshot.exists:
                raise ValueError("ΤΟ ΠΟΣΤΟ ΔΕΝ ΒΡΕΘΗΚΕ")

            data = snapshot.to_dict() or {}

            if data.get("status", "active") != "active":
                raise ValueError("ΤΟ ΠΟΣΤΟ ΔΕΝ ΕΙΝΑΙ ΕΝΕΡΓΟ")

            name = data.get("name", "").strip().upper()

            if not name:
                raise ValueError("ΜΗ ΕΓΚΥΡΟ ΟΝΟΜΑ ΠΟΣΤΟΥ")

            transaction.update(
                position_ref,
                {
                    "status": "deleting",
                    "deletion_id": deletion_id,
                    "deleting_since": firestore.SERVER_TIMESTAMP
                }
            )

            return name

        name = lock_position(db.transaction())

        try:
            reservations = list(
                db.collection_group("reservations")
                .where("position_id", "==", position_id)
                .limit(1)
                .stream()
            )

            if reservations:
                raise ValueError(
                    "ΤΟ ΠΟΣΤΟ ΧΡΗΣΙΜΟΠΟΙΕΙΤΑΙ ΣΕ ΚΡΑΤΗΣΕΙΣ "
                    "ΚΑΙ ΔΕΝ ΜΠΟΡΕΙ ΝΑ ΔΙΑΓΡΑΦΕΙ"
                )

            name_ref = db.collection(
                "position_names"
            ).document(name)

            @firestore.transactional
            def finalize_delete(transaction):
                snapshot = position_ref.get(transaction=transaction)

                if not snapshot.exists:
                    raise ValueError("ΤΟ ΠΟΣΤΟ ΔΕΝ ΒΡΕΘΗΚΕ")

                data = snapshot.to_dict() or {}

                if (
                    data.get("status") != "deleting"
                    or data.get("deletion_id") != deletion_id
                ):
                    raise ValueError("Η ΚΑΤΑΣΤΑΣΗ ΠΟΣΤΟΥ ΑΛΛΑΞΕ")

                transaction.update(
                    position_ref,
                    {"status": "deleted"}
                )

                transaction.delete(name_ref)

            finalize_delete(db.transaction())

            return {
                "deleted": True,
                "position_id": position_id
            }

        except Exception:
            @firestore.transactional
            def restore_position(transaction):
                snapshot = position_ref.get(transaction=transaction)

                if not snapshot.exists:
                    return

                data = snapshot.to_dict() or {}

                if (
                    data.get("status") == "deleting"
                    and data.get("deletion_id") == deletion_id
                ):
                    transaction.update(
                        position_ref,
                        {
                            "status": "active",
                            "deletion_id": firestore.DELETE_FIELD,
                            "deleting_since": firestore.DELETE_FIELD
                        }
                    )

            restore_position(db.transaction())
            raise


    @staticmethod
    def update_position(position_id, name, capacity):
        if not isinstance(name, str):
            raise ValueError("ΜΗ ΕΓΚΥΡΟ ΟΝΟΜΑ ΠΟΣΤΟΥ")

        name = name.strip().upper()

        if not name:
            raise ValueError("ΓΡΑΨΕ ΟΝΟΜΑ ΠΟΣΤΟΥ")

        if type(capacity) is not int or capacity < 0:
            raise ValueError("ΜΗ ΕΓΚΥΡΗ ΧΩΡΗΤΙΚΟΤΗΤΑ")

        db = FirebaseService.get_db()

        position_ref = db.collection("positions").document(position_id)
        transaction = db.transaction()

        @firestore.transactional
        def update_in_transaction(transaction):
            snapshot = position_ref.get(transaction=transaction)

            if not snapshot.exists:
                raise ValueError("ΤΟ ΠΟΣΤΟ ΔΕΝ ΒΡΕΘΗΚΕ")

            data = snapshot.to_dict() or {}

            if data.get("status", "active") != "active":
                raise ValueError("ΤΟ ΠΟΣΤΟ ΔΕΝ ΕΙΝΑΙ ΕΝΕΡΓΟ")

            old_name = data.get("name", "").strip().upper()

            if not old_name:
                raise ValueError("ΜΗ ΕΓΚΥΡΟ ΠΑΛΙΟ ΟΝΟΜΑ")

            if old_name != name:
                reservations = list(
                    db.collection_group("reservations")
                    .where("position_id", "==", position_id)
                    .limit(1)
                    .stream(transaction=transaction)
                )

                if reservations:
                    raise ValueError(
                        "ΤΟ ΠΟΣΤΟ ΧΡΗΣΙΜΟΠΟΙΕΙΤΑΙ ΣΕ ΚΡΑΤΗΣΕΙΣ "
                        "ΚΑΙ ΔΕΝ ΜΠΟΡΕΙ ΝΑ ΜΕΤΟΝΟΜΑΣΤΕΙ"
                    )

                old_name_ref = db.collection(
                    "position_names"
                ).document(old_name)

                new_name_ref = db.collection(
                    "position_names"
                ).document(name)

                new_name_snapshot = new_name_ref.get(
                    transaction=transaction
                )

                if new_name_snapshot.exists:
                    raise ValueError("ΤΟ ΠΟΣΤΟ ΥΠΑΡΧΕΙ ΗΔΗ")

                transaction.set(
                    new_name_ref,
                    {"position_id": position_id}
                )

                transaction.delete(old_name_ref)

            transaction.update(
                position_ref,
                {
                    "name": name,
                    "capacity": capacity
                }
            )

            return {
                "id": position_id,
                "name": name,
                "capacity": capacity
            }

        return update_in_transaction(transaction)


    @staticmethod
    def create_position(name, capacity=0):
        name = name.strip().upper()

        if not name:
            raise ValueError("ΓΡΑΨΕ ΟΝΟΜΑ ΠΟΣΤΟΥ")

        if type(capacity) is not int or capacity < 0:
            raise ValueError("ΜΗ ΕΓΚΥΡΗ ΧΩΡΗΤΙΚΟΤΗΤΑ")

        db = FirebaseService.get_db()

        position_id = str(uuid.uuid4())

        position_ref = db.collection("positions").document(position_id)
        name_ref = db.collection("position_names").document(name)

        transaction = db.transaction()

        @firestore.transactional
        def create_in_transaction(transaction):
            name_snapshot = name_ref.get(transaction=transaction)

            if name_snapshot.exists:
                return False

            transaction.set(
                name_ref,
                {"position_id": position_id}
            )

            transaction.set(
                position_ref,
                {
                    "name": name,
                    "capacity": capacity,
                    "status": "active"
                }
            )

            return True

        created = create_in_transaction(transaction)

        if not created:
            raise ValueError("ΤΟ ΠΟΣΤΟ ΥΠΑΡΧΕΙ ΗΔΗ")

        return {
            "id": position_id,
            "name": name,
            "capacity": capacity
        }
