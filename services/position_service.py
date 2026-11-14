import uuid



from models.position import Position



class PositionService:

    _positions = [
        Position(
            name="Κ",
            capacity=0,
            position_id="position_1"
        ),
        Position(
            name="DJ",
            capacity=0,
            position_id="position_2"
        ),
        Position(
            name="ΜΠΑΡ",
            capacity=0,
            position_id="position_3"
        ),
        Position(
            name="ΠΑΝΩ ΜΠΑΡ",
            capacity=0,
            position_id="position_4"
        )
    ]


    @classmethod
    def load_positions_from_api(cls, api_client):
        positions_data = api_client.get_positions()

        positions = []

        for data in positions_data:
            position = Position(
                name=data["name"],
                capacity=data["capacity"],
                position_id=data["id"]
            )

            positions.append(position)

        cls._positions = positions

        return cls.get_positions()


    @classmethod
    def load_positions(cls):

        db = FirebaseService.get_db()

        positions_ref = db.collection(
            "positions"
        )

        setup_ref = (
            db.collection("system")
            .document("positions_setup")
        )

        documents = list(
            positions_ref.stream()
        )

        # Αν υπάρχουν ήδη πόστα,
        # τα φορτώνουμε μόνο από το Firebase.
        # Δεν πειράζουμε το position_names registry.
        if documents:

            cls._positions = []

            for document in documents:

                data = document.to_dict()

                position = Position(
                    name=data.get(
                        "name",
                        ""
                    ),
                    capacity=data.get(
                        "capacity",
                        0
                    ),
                    position_id=document.id
                )

                cls._positions.append(
                    position
                )

            return

        # Αν δεν υπάρχουν πόστα,
        # ελέγχουμε αν το αρχικό setup
        # έχει ήδη πραγματοποιηθεί.
        setup_snapshot = setup_ref.get()

        if setup_snapshot.exists:

            cls._positions = []
            return

        # Πραγματική πρώτη εκτέλεση.
        # Δημιουργούμε τα αρχικά πόστα
        # και το registry των ονομάτων.
        names_ref = db.collection(
            "position_names"
        )

        batch = db.batch()

        for position in cls._positions:

            position_ref = (
                positions_ref.document(
                    position.id
                )
            )

            name_ref = (
                names_ref.document(
                    position.name
                )
            )

            batch.set(
                position_ref,
                {
                    "name":
                        position.name,
                    "capacity":
                        position.capacity,
                    "status":
                        "active"
                }
            )

            batch.set(
                name_ref,
                {
                    "position_id":
                        position.id
                }
            )

        batch.set(
            setup_ref,
            {
                "initialized": True
            }
        )

        batch.commit()

    @classmethod
    def get_positions(cls):
        return sorted(
            cls._positions,
            key=lambda position: position.name
        )

    @classmethod
    def get_position(cls, position_id):

        for position in cls._positions:
            if position.id == position_id:
                return position

        return None

    @classmethod
    def add_position(
        cls,
        name,
        capacity=0
    ):

        name = name.strip().upper()

        if not name:
            return (
                False,
                "ΓΡΑΨΕ ΟΝΟΜΑ ΠΟΣΤΟΥ"
            )

        if capacity < 0:
            return (
                False,
                "ΤΟ ΟΡΙΟ ΔΕΝ ΜΠΟΡΕΙ "
                "ΝΑ ΕΙΝΑΙ ΑΡΝΗΤΙΚΟ"
            )

        db = FirebaseService.get_db()

        position_id = str(
            uuid.uuid4()
        )

        position_ref = (
            db.collection("positions")
            .document(position_id)
        )

        # Κάθε όνομα έχει ένα μοναδικό
        # document στο registry.
        name_ref = (
            db.collection("position_names")
            .document(name)
        )

        transaction = db.transaction()

        @firestore.transactional
        def add_in_transaction(
            transaction
        ):

            name_snapshot = name_ref.get(
                transaction=transaction
            )

            if name_snapshot.exists:
                return False

            transaction.set(
                name_ref,
                {
                    "position_id": position_id
                }
            )

            transaction.set(
                position_ref,
                {
                    "name": name,
                    "capacity": capacity
                }
            )

            return True

        created = add_in_transaction(
            transaction
        )

        if not created:
            return (
                False,
                "ΤΟ ΠΟΣΤΟ ΥΠΑΡΧΕΙ ΗΔΗ"
            )

        position = Position(
            name=name,
            capacity=capacity,
            position_id=position_id
        )

        cls._positions.append(
            position
        )

        return (
            True,
            "ΤΟ ΠΟΣΤΟ ΠΡΟΣΤΕΘΗΚΕ"
        )

    @classmethod
    def update_position(
        cls,
        position_id,
        name,
        capacity
    ):

        position = cls.get_position(
            position_id
        )

        if position is None:
            return (
                False,
                "ΤΟ ΠΟΣΤΟ ΔΕΝ ΒΡΕΘΗΚΕ"
            )

        name = name.strip().upper()

        if not name:
            return (
                False,
                "ΓΡΑΨΕ ΟΝΟΜΑ ΠΟΣΤΟΥ"
            )

        if capacity < 0:
            return (
                False,
                "ΤΟ ΟΡΙΟ ΔΕΝ ΜΠΟΡΕΙ "
                "ΝΑ ΕΙΝΑΙ ΑΡΝΗΤΙΚΟ"
            )

        db = FirebaseService.get_db()

        position_ref = (
            db.collection("positions")
            .document(position_id)
        )

        new_name_ref = (
            db.collection("position_names")
            .document(name)
        )

        transaction = db.transaction()

        @firestore.transactional
        def update_in_transaction(
            transaction
        ):

            position_snapshot = (
                position_ref.get(
                    transaction=transaction
                )
            )

            if not position_snapshot.exists:
                return None

            position_data = (
                position_snapshot.to_dict()
            )

            # Το πραγματικό τρέχον όνομα
            # έρχεται από το Firestore,
            # όχι από την τοπική μνήμη.
            current_name = (
                position_data.get(
                    "name",
                    ""
                ).upper()
            )

            if not current_name:
                return None

            # Δεν επιτρέπουμε αλλαγές
            # όσο το πόστο διαγράφεται.
            status = position_data.get(
                "status",
                "active"
            )

            if status != "active":
                return None

            current_name_ref = (
                db.collection("position_names")
                .document(current_name)
            )

            # Αν αλλάζει το όνομα,
            # κατοχυρώνουμε πρώτα το νέο.
            if current_name != name:

                new_name_snapshot = (
                    new_name_ref.get(
                        transaction=transaction
                    )
                )

                if new_name_snapshot.exists:

                    name_data = (
                        new_name_snapshot.to_dict()
                    )

                    existing_position_id = (
                        name_data.get(
                            "position_id"
                        )
                    )

                    if (
                        existing_position_id
                        != position_id
                    ):
                        return None

                transaction.set(
                    new_name_ref,
                    {
                        "position_id":
                            position_id
                    }
                )

                transaction.delete(
                    current_name_ref
                )

            transaction.update(
                position_ref,
                {
                    "name": name,
                    "capacity": capacity
                }
            )

            return current_name

        old_name = update_in_transaction(
            transaction
        )

        if old_name is None:
            return (
                False,
                "ΤΟ ΠΟΣΤΟ ΔΕΝ ΜΠΟΡΕΙ "
                "ΝΑ ΕΝΗΜΕΡΩΘΕΙ"
            )

        # Αν άλλαξε το όνομα,
        # ενημερώνουμε το εμφανιζόμενο
        # όνομα στις υπάρχουσες κρατήσεις.
        if old_name != name:

            reservations_query = (
                db.collection_group("reservations")
                .where(
                    "position_id",
                    "==",
                    position_id
                )
            )

            reservation_documents = list(
                reservations_query.stream()
            )

            batch = db.batch()

            for reservation_document in (
                reservation_documents
            ):

                batch.update(
                    reservation_document.reference,
                    {
                        "position": name
                    }
                )

            batch.commit()

        position.name = name
        position.capacity = capacity

        return (
            True,
            "ΤΟ ΠΟΣΤΟ ΕΝΗΜΕΡΩΘΗΚΕ"
        )

    @classmethod
    def delete_position(
        cls,
        position_id
    ):

        position = cls.get_position(
            position_id
        )

        if position is None:
            return (
                False,
                "ΤΟ ΠΟΣΤΟ ΔΕΝ ΒΡΕΘΗΚΕ"
            )

        db = FirebaseService.get_db()

        position_ref = (
            db.collection("positions")
            .document(position_id)
        )

        # Πρώτα κλειδώνουμε το πόστο.
        # Παράλληλα παίρνουμε το πραγματικό
        # τρέχον όνομα από το Firestore.
        transaction = db.transaction()

        @firestore.transactional
        def lock_position(
            transaction
        ):

            snapshot = position_ref.get(
                transaction=transaction
            )

            if not snapshot.exists:
                return None

            data = snapshot.to_dict()

            status = data.get(
                "status",
                "active"
            )

            if status != "active":
                return None

            current_name = (
                data.get(
                    "name",
                    ""
                ).upper()
            )

            if not current_name:
                return None

            transaction.update(
                position_ref,
                {
                    "status": "deleting"
                }
            )

            return current_name

        current_name = lock_position(
            transaction
        )

        if current_name is None:
            return (
                False,
                "ΤΟ ΠΟΣΤΟ ΔΕΝ ΕΙΝΑΙ "
                "ΔΙΑΘΕΣΙΜΟ ΓΙΑ ΔΙΑΓΡΑΦΗ"
            )

        # Τώρα που το πόστο είναι κλειδωμένο,
        # ελέγχουμε όλες τις κρατήσεις
        # όλων των βραδιών.
        reservations_query = (
            db.collection_group("reservations")
            .where(
                "position_id",
                "==",
                position_id
            )
            .limit(1)
        )

        matching_reservations = list(
            reservations_query.stream()
        )

        # Αν χρησιμοποιείται, ακυρώνουμε
        # τη διαγραφή και το ενεργοποιούμε ξανά.
        if matching_reservations:

            position_ref.update(
                {
                    "status": "active"
                }
            )

            return (
                False,
                "ΤΟ ΠΟΣΤΟ ΧΡΗΣΙΜΟΠΟΙΕΙΤΑΙ "
                "ΣΕ ΚΡΑΤΗΣΕΙΣ ΚΑΙ ΔΕΝ "
                "ΜΠΟΡΕΙ ΝΑ ΔΙΑΓΡΑΦΕΙ"
            )

        # Το registry document προκύπτει
        # από το πραγματικό όνομα που μόλις
        # διαβάσαμε από το Firestore.
        name_ref = (
            db.collection("position_names")
            .document(current_name)
        )

        batch = db.batch()

        batch.delete(
            position_ref
        )

        batch.delete(
            name_ref
        )

        batch.commit()

        cls._positions.remove(
            position
        )

        return (
            True,
            "ΤΟ ΠΟΣΤΟ ΔΙΑΓΡΑΦΗΚΕ"
        )
