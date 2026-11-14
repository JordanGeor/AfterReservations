from models.reservation import Reservation


from services.capacity_service import CapacityService
from services.position_service import PositionService


class ReservationService:

    
    
    @classmethod
    def load_reservations(cls, night, api_client=None):
        if night is None:
            return

        if api_client is None:
            raise ValueError("ΑΠΑΙΤΕΙΤΑΙ API CLIENT")

        response = api_client.get_reservations(night.id)

        reservation_items = response.get(
            "reservations", []
        )

        reservations = []

        for item in reservation_items:
            data = item.get("data", {})

            reservation = Reservation(
                name=data.get("name", ""),
                people=data.get("people", 0),
                position=data.get("position", ""),
                arrived_people=data.get(
                    "arrived_people", 0
                ),
                reservation_id=item.get("id"),
                position_id=data.get("position_id"),
                position_note=data.get(
                    "position_note", ""
                )
            )

            reservations.append(reservation)

        night.reservations = reservations

    def get_current_night(self, manager):
        return getattr(manager, "current_night", None)

    def get_reservations(self, manager):
        night = self.get_current_night(manager)

        if night is None:
            return []

        return sorted(
            night.reservations,
            key=lambda reservation: reservation.name
        )

    def get_reservation(
        self,
        manager,
        reservation_id
    ):
        night = self.get_current_night(manager)

        if night is None:
            return None

        for reservation in night.reservations:
            if reservation.id == reservation_id:
                return reservation

        return None

    def check_capacity(
        self,
        manager,
        people,
        position_name,
        exclude_reservation_id=None
    ):
        night = self.get_current_night(manager)

        if night is None:
            return {
                "allowed": False,
                "warning": False,
                "message": "ΔΕΝ ΕΧΕΙ ΕΠΙΛΕΓΕΙ ΒΡΑΔΙΑ"
            }

        reservations = [
            reservation
            for reservation in night.reservations
            if reservation.id != exclude_reservation_id
        ]

        # -------------------------
        # ΣΥΝΟΛΙΚΗ ΧΩΡΗΤΙΚΟΤΗΤΑ
        # -------------------------

        current_total = sum(
            reservation.people
            for reservation in reservations
        )

        new_total = current_total + people

        total_limit = CapacityService.total_capacity

        # -------------------------
        # ΟΡΙΟ ΠΟΣΤΟΥ
        # -------------------------

        selected_position = None

        for position in PositionService.get_positions():
            if position.name == position_name.upper():
                selected_position = position
                break

        if selected_position is None:
            return {
                "allowed": False,
                "warning": False,
                "message": "ΤΟ ΠΟΣΤΟ ΔΕΝ ΒΡΕΘΗΚΕ"
            }

        position_limit = selected_position.capacity

        current_position_total = sum(
            reservation.people
            for reservation in reservations
            if reservation.position == selected_position.name
        )

        new_position_total = (
            current_position_total + people
        )

        # -------------------------
        # ΕΛΕΓΧΟΣ ΥΠΕΡΒΑΣΗΣ
        # -------------------------

        exceeded_messages = []

        if (
            total_limit > 0
            and new_total > total_limit
        ):
            exceeded_messages.append(
                f"ΣΥΝΟΛΙΚΟ ΟΡΙΟ: "
                f"{new_total}/{total_limit}"
            )

        if (
            position_limit > 0
            and new_position_total > position_limit
        ):
            exceeded_messages.append(
                f"ΟΡΙΟ {selected_position.name}: "
                f"{new_position_total}/{position_limit}"
            )

        if exceeded_messages:

            message = "\n".join(
                exceeded_messages
            )

            if CapacityService.hard_limit:
                return {
                    "allowed": False,
                    "warning": True,
                    "message": (
                        "ΥΠΕΡΒΑΣΗ ΟΡΙΟΥ\n"
                        + message
                    )
                }

            return {
                "allowed": True,
                "warning": True,
                "message": (
                    "ΠΡΟΕΙΔΟΠΟΙΗΣΗ - ΥΠΕΡΒΑΣΗ ΟΡΙΟΥ\n"
                    + message
                )
            }

        # -------------------------
        # ΠΡΟΕΙΔΟΠΟΙΗΣΗ ΠΛΗΡΟΤΗΤΑΣ
        # -------------------------

        warning_messages = []

        warning_percentage = (
            CapacityService.warning_percentage
        )

        if total_limit > 0:

            total_percentage = (
                new_total / total_limit
            ) * 100

            if total_percentage >= warning_percentage:
                warning_messages.append(
                    f"ΣΥΝΟΛΟ: "
                    f"{new_total}/{total_limit} "
                    f"({total_percentage:.0f}%)"
                )

        if position_limit > 0:

            position_percentage = (
                new_position_total
                / position_limit
            ) * 100

            if (
                position_percentage
                >= warning_percentage
            ):
                warning_messages.append(
                    f"{selected_position.name}: "
                    f"{new_position_total}/"
                    f"{position_limit} "
                    f"({position_percentage:.0f}%)"
                )

        if warning_messages:
            return {
                "allowed": True,
                "warning": True,
                "message": (
                    "ΠΡΟΕΙΔΟΠΟΙΗΣΗ ΠΛΗΡΟΤΗΤΑΣ\n"
                    + "\n".join(warning_messages)
                )
            }

        return {
            "allowed": True,
            "warning": False,
            "message": ""
        }

    def add_reservation(
        self,
        manager,
        name,
        people,
        position,
        position_note=""
    ):
        position_note = position_note.strip().upper()
        night = self.get_current_night(manager)

        if night is None:
            return None

        position_name = position.upper()

        selected_position = None

        for existing_position in (
            PositionService.get_positions()
        ):
            if (
                existing_position.name
                == position_name
            ):
                selected_position = existing_position
                break

        if selected_position is None:
            return None

        reservation = Reservation(
            name=name,
            people=people,
            position=position_name,
            position_id=selected_position.id
        )

        db = FirebaseService.get_db()

        night_ref = (
            db.collection("nights")
            .document(night.id)
        )

        reservation_ref = (
            night_ref
            .collection("reservations")
            .document(reservation.id)
        )

        settings_ref = (
            db.collection("settings")
            .document("venue")
        )

        position_ref = (
            db.collection("positions")
            .document(reservation.position_id)
        )

        transaction = db.transaction()

        @firestore.transactional
        def add_in_transaction(transaction):

            night_snapshot = night_ref.get(
                transaction=transaction
            )

            settings_snapshot = settings_ref.get(
                transaction=transaction
            )

            position_snapshot = position_ref.get(
                transaction=transaction
            )

            if (
                not night_snapshot.exists
                or not position_snapshot.exists
            ):
                return False

            night_data = (
                night_snapshot.to_dict()
            )

            night_status = (
                night_data.get(
                    "status",
                    "active"
                )
            )

            if night_status != "active":
                return False

            settings_data = (
                settings_snapshot.to_dict()
                if settings_snapshot.exists
                else {}
            )

            position_data = (
                position_snapshot.to_dict()
            )

            position_status = (
                position_data.get(
                    "status",
                    "active"
                )
            )

            if position_status != "active":
                return False

            current_position_name = (
                position_data.get(
                    "name",
                    ""
                ).upper()
            )

            if not current_position_name:
                return False

            current_total = (
                night_data.get(
                    "total_people",
                    0
                )
            )

            position_totals = dict(
                night_data.get(
                    "position_totals",
                    {}
                )
            )

            current_position_total = (
                position_totals.get(
                    reservation.position_id,
                    0
                )
            )

            new_total = (
                current_total
                + reservation.people
            )

            new_position_total = (
                current_position_total
                + reservation.people
            )

            total_limit = (
                settings_data.get(
                    "total_capacity",
                    0
                )
            )

            hard_limit = (
                settings_data.get(
                    "hard_limit",
                    False
                )
            )

            position_limit = (
                position_data.get(
                    "capacity",
                    0
                )
            )

            if hard_limit:

                if (
                    total_limit > 0
                    and new_total > total_limit
                ):
                    return False

                if (
                    position_limit > 0
                    and new_position_total
                    > position_limit
                ):
                    return False

            transaction.set(
                reservation_ref,
                {
                    "name":
                        reservation.name,
                    "people":
                        reservation.people,
                    "position":
                        current_position_name,
                    "position_id":
                        reservation.position_id,
                    "arrived_people":
                        reservation.arrived_people,
                    "position_note":
                        position_note
                }
            )

            position_totals[
                reservation.position_id
            ] = new_position_total

            transaction.update(
                night_ref,
                {
                    "total_people":
                        new_total,
                    "position_totals":
                        position_totals
                }
            )

            return current_position_name

        final_position_name = (
            add_in_transaction(
                transaction
            )
        )

        if not final_position_name:
            return None

        reservation.position = (
            final_position_name
        )

        reservation.position_note = position_note

        night.reservations.append(
            reservation
        )

        return reservation
    
    def update_reservation(
        self,
        manager,
        reservation_id,
        name,
        people,
        position,
        position_note=""
    ):
        
        position_note = position_note.strip().upper()

        night = self.get_current_night(manager)

        if night is None:
            return False

        requested_position_name = (
            position.upper()
        )

        selected_position = None

        for existing_position in (
            PositionService.get_positions()
        ):
            if (
                existing_position.name
                == requested_position_name
            ):
                selected_position = (
                    existing_position
                )
                break

        if selected_position is None:
            return False

        new_position_id = (
            selected_position.id
        )

        db = FirebaseService.get_db()

        night_ref = (
            db.collection("nights")
            .document(night.id)
        )

        reservation_ref = (
            night_ref
            .collection("reservations")
            .document(reservation_id)
        )

        settings_ref = (
            db.collection("settings")
            .document("venue")
        )

        position_ref = (
            db.collection("positions")
            .document(new_position_id)
        )

        transaction = db.transaction()

        @firestore.transactional
        def update_in_transaction(
            transaction
        ):

            night_snapshot = night_ref.get(
                transaction=transaction
            )

            reservation_snapshot = (
                reservation_ref.get(
                    transaction=transaction
                )
            )

            settings_snapshot = (
                settings_ref.get(
                    transaction=transaction
                )
            )

            position_snapshot = (
                position_ref.get(
                    transaction=transaction
                )
            )

            if (
                not night_snapshot.exists
                or not reservation_snapshot.exists
                or not position_snapshot.exists
            ):
                return False

            night_data = (
                night_snapshot.to_dict()
            )

            night_status = (
                night_data.get(
                    "status",
                    "active"
                )
            )

            if night_status != "active":
                return False

            reservation_data = (
                reservation_snapshot.to_dict()
            )

            settings_data = (
                settings_snapshot.to_dict()
                if settings_snapshot.exists
                else {}
            )

            position_data = (
                position_snapshot.to_dict()
            )

            position_status = (
                position_data.get(
                    "status",
                    "active"
                )
            )

            if position_status != "active":
                return False

            old_people = (
                reservation_data.get(
                    "people",
                    0
                )
            )

            old_position_id = (
                reservation_data.get(
                    "position_id"
                )
            )

            if not old_position_id:
                return False

            arrived_people = (
                reservation_data.get(
                    "arrived_people",
                    0
                )
            )

            if people < arrived_people:
                return False

            new_position_name = (
                position_data.get(
                    "name",
                    ""
                ).upper()
            )

            if not new_position_name:
                return False

            current_total = (
                night_data.get(
                    "total_people",
                    0
                )
            )

            position_totals = dict(
                night_data.get(
                    "position_totals",
                    {}
                )
            )

            new_total = (
                current_total
                - old_people
                + people
            )

            # Αν παραμένει στο ίδιο πόστο,
            # αλλάζουμε μόνο τον αριθμό ατόμων.
            if (
                old_position_id
                == new_position_id
            ):

                current_position_total = (
                    position_totals.get(
                        new_position_id,
                        0
                    )
                )

                new_position_total = (
                    current_position_total
                    - old_people
                    + people
                )

                position_totals[
                    new_position_id
                ] = new_position_total

            # Αν αλλάζει πόστο,
            # αφαιρούμε από το παλιό ID
            # και προσθέτουμε στο νέο ID.
            else:

                old_position_total = (
                    position_totals.get(
                        old_position_id,
                        0
                    )
                )

                position_totals[
                    old_position_id
                ] = max(
                    0,
                    old_position_total
                    - old_people
                )

                current_new_position_total = (
                    position_totals.get(
                        new_position_id,
                        0
                    )
                )

                new_position_total = (
                    current_new_position_total
                    + people
                )

                position_totals[
                    new_position_id
                ] = new_position_total

            total_limit = (
                settings_data.get(
                    "total_capacity",
                    0
                )
            )

            hard_limit = (
                settings_data.get(
                    "hard_limit",
                    False
                )
            )

            position_limit = (
                position_data.get(
                    "capacity",
                    0
                )
            )

            if hard_limit:

                if (
                    total_limit > 0
                    and new_total > total_limit
                ):
                    return False

                if (
                    position_limit > 0
                    and new_position_total
                    > position_limit
                ):
                    return False

            transaction.update(
                reservation_ref,
                {
                    "name":
                        name.upper(),
                    "people":
                        people,
                    "position":
                        new_position_name,
                    "position_id":
                        new_position_id,
                    "position_note": 
                        position_note
                }
            )

            transaction.update(
                night_ref,
                {
                    "total_people":
                        new_total,
                    "position_totals":
                        position_totals
                }
            )

            return new_position_name

        final_position_name = (
            update_in_transaction(
                transaction
            )
        )

        if not final_position_name:
            return False

        reservation = (
            self.get_reservation(
                manager,
                reservation_id
            )
        )

        if reservation is not None:

            reservation.name = (
                name.upper()
            )

            reservation.people = people

            reservation.position = (
                final_position_name
            )

            reservation.position_id = (
                new_position_id
            )

            reservation.position_note = position_note

        return True

    def cancel_reservation(
        self,
        manager,
        reservation_id
    ):
        night = self.get_current_night(manager)

        if night is None:
            return False

        db = FirebaseService.get_db()

        night_ref = (
            db.collection("nights")
            .document(night.id)
        )

        reservation_ref = (
            night_ref
            .collection("reservations")
            .document(reservation_id)
        )

        transaction = db.transaction()

        @firestore.transactional
        def cancel_in_transaction(transaction):

            night_snapshot = night_ref.get(
                transaction=transaction
            )

            reservation_snapshot = (
                reservation_ref.get(
                    transaction=transaction
                )
            )

            if (
                not night_snapshot.exists
                or not reservation_snapshot.exists
            ):
                return False

            night_data = (
                night_snapshot.to_dict()
            )

            night_status = (
                night_data.get(
                    "status",
                    "active"
                )
            )

            if night_status != "active":
                return False

            reservation_data = (
                reservation_snapshot.to_dict()
            )

            people = reservation_data.get(
                "people",
                0
            )

            position_id = (
                reservation_data.get(
                    "position_id"
                )
            )

            if not position_id:
                return False

            current_total = (
                night_data.get(
                    "total_people",
                    0
                )
            )

            position_totals = dict(
                night_data.get(
                    "position_totals",
                    {}
                )
            )

            current_position_total = (
                position_totals.get(
                    position_id,
                    0
                )
            )

            new_total = max(
                0,
                current_total - people
            )

            new_position_total = max(
                0,
                current_position_total - people
            )

            position_totals[
                position_id
            ] = new_position_total

            transaction.delete(
                reservation_ref
            )

            transaction.update(
                night_ref,
                {
                    "total_people":
                        new_total,
                    "position_totals":
                        position_totals
                }
            )

            return True

        success = (
            cancel_in_transaction(
                transaction
            )
        )

        if not success:
            return False

        reservation = (
            self.get_reservation(
                manager,
                reservation_id
            )
        )

        if reservation is not None:
            night.reservations.remove(
                reservation
            )

        return True

    def check_people(
        self,
        manager,
        reservation_id,
        amount
    ):

        night = self.get_current_night(manager)

        if night is None:
            return False

        if amount <= 0:
            return False

        db = FirebaseService.get_db()

        night_ref = (
            db.collection("nights")
            .document(night.id)
        )

        reservation_ref = (
            night_ref
            .collection("reservations")
            .document(reservation_id)
        )

        transaction = db.transaction()

        @firestore.transactional
        def update_in_transaction(transaction):

            night_snapshot = night_ref.get(
                transaction=transaction
            )

            reservation_snapshot = (
                reservation_ref.get(
                    transaction=transaction
                )
            )

            if (
                not night_snapshot.exists
                or not reservation_snapshot.exists
            ):
                return None

            night_data = (
                night_snapshot.to_dict()
            )

            night_status = (
                night_data.get(
                    "status",
                    "active"
                )
            )

            if night_status != "active":
                return None

            data = reservation_snapshot.to_dict()

            people = data.get("people", 0)

            arrived_people = data.get(
                "arrived_people",
                0
            )

            new_arrived_people = (
                arrived_people + amount
            )

            if new_arrived_people > people:
                return None

            transaction.update(
                reservation_ref,
                {
                    "arrived_people":
                    new_arrived_people
                }
            )

            return new_arrived_people

        new_arrived_people = (
            update_in_transaction(transaction)
        )

        if new_arrived_people is None:
            return False

        reservation = self.get_reservation(
            manager,
            reservation_id
        )

        if reservation is not None:
            reservation.arrived_people = (
                new_arrived_people
            )

        return True


    def get_totals(self, manager):
        reservations = self.get_reservations(manager)

        total_reservations = len(reservations)

        total_people = sum(
            reservation.people
            for reservation in reservations
        )

        total_checked = sum(
            reservation.arrived_people
            for reservation in reservations
        )

        return (
            total_reservations,
            total_people,
            total_checked
        )
