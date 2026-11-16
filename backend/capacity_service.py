
from firebase_service import FirebaseService
from reservation_service import ReservationService
from position_service import PositionService

class CapacityService:

    @staticmethod
    def get_settings():
        db = FirebaseService.get_db()

        document = db.collection("settings").document("venue").get()

        if not document.exists:
            return None

        data = document.to_dict() or {}

        return {
            "total_capacity": data.get("total_capacity", 0),
            "warning_percentage": data.get("warning_percentage", 90),
            "hard_limit": data.get("hard_limit", False),
            "history_retention_days": data.get(
                "history_retention_days", 15
            )
        }


    @staticmethod
    def get_night_capacity(night_id):
        settings = CapacityService.get_settings()

        if settings is None:
            return None

        reservations = ReservationService.list_reservations(night_id)

        if reservations is None:
            return None

        total_people = sum(
            reservation["data"].get("people", 0)
            for reservation in reservations
        )

        total_capacity = settings["total_capacity"]

        remaining = (
            max(0, total_capacity - total_people)
            if total_capacity > 0
            else None
        )

        return {
            "night_id": night_id,
            "total_people": total_people,
            "total_capacity": total_capacity,
            "remaining": remaining,
            "hard_limit": settings["hard_limit"],
            "warning_percentage": settings["warning_percentage"]
        }


    @staticmethod
    def get_position_capacity(night_id, position_id):
        position = PositionService.get_position_by_id(position_id)

        if position is None:
            return None

        reservations = ReservationService.list_reservations(night_id)

        if reservations is None:
            return None

        reserved_people = sum(
            reservation["data"].get("people", 0)
            for reservation in reservations
            if reservation["data"].get("position_id") == position_id
        )

        capacity = position["capacity"]

        remaining = (
            max(0, capacity - reserved_people)
            if capacity > 0
            else None
        )

        return {
            "position_id": position_id,
            "position_name": position["name"],
            "reserved_people": reserved_people,
            "capacity": capacity,
            "remaining": remaining
        }


    @staticmethod
    def check_reservation_capacity(night_id, position_id, people):
        if not isinstance(people, int) or isinstance(people, bool) or people < 1:
            return None

        night = CapacityService.get_night_capacity(night_id)
        position = CapacityService.get_position_capacity(
            night_id, position_id
        )

        if night is None or position is None:
            return None

        total_after = night["total_people"] + people
        position_after = position["reserved_people"] + people

        total_limit = night["total_capacity"]
        position_limit = position["capacity"]

        exceeds_total = (
            total_limit > 0 and total_after > total_limit
        )

        exceeds_position = (
            position_limit > 0 and position_after > position_limit
        )

        warning_threshold = night["warning_percentage"]

        warning_total = (
            total_limit > 0
            and total_after * 100 >= total_limit * warning_threshold
        )

        warning_position = (
            position_limit > 0
            and position_after * 100 >= position_limit * warning_threshold
        )

        allowed = not (
            night["hard_limit"]
            and (exceeds_total or exceeds_position)
        )

        return {
            "allowed": allowed,
            "exceeds_total": exceeds_total,
            "exceeds_position": exceeds_position,
            "warning_total": warning_total,
            "warning_position": warning_position,
            "total_after": total_after,
            "position_after": position_after
        }


    @staticmethod
    def evaluate_capacity(
        new_total_people,
        new_position_people,
        total_capacity,
        position_capacity,
        hard_limit,
        warning_percentage
    ):
        exceeds_total = (
            total_capacity > 0
            and new_total_people > total_capacity
        )

        exceeds_position = (
            position_capacity > 0
            and new_position_people > position_capacity
        )

        warning_total = (
            total_capacity > 0
            and new_total_people * 100
            >= total_capacity * warning_percentage
        )

        warning_position = (
            position_capacity > 0
            and new_position_people * 100
            >= position_capacity * warning_percentage
        )

        allowed = not (
            hard_limit
            and (exceeds_total or exceeds_position)
        )

        return {
            "allowed": allowed,
            "exceeds_total": exceeds_total,
            "exceeds_position": exceeds_position,
            "warning_total": warning_total,
            "warning_position": warning_position
        }


    @staticmethod
    def get_settings_in_transaction(transaction, settings_ref):
        snapshot = settings_ref.get(transaction=transaction)

        if not snapshot.exists:
            return None

        data = snapshot.to_dict() or {}

        return {
            "total_capacity": data.get("total_capacity", 0),
            "warning_percentage": data.get("warning_percentage", 90),
            "hard_limit": data.get("hard_limit", False)
        }
