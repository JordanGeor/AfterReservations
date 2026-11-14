import uuid


class Night:

    def __init__(
        self,
        date,
        night_id=None
    ):
        self.id = night_id or str(uuid.uuid4())
        self.date = date
        self.reservations = []

    @property
    def reservation_count(self):
        return len(self.reservations)

    @property
    def total_people(self):
        return sum(
            reservation.people
            for reservation in self.reservations
        )

    @property
    def total_checked(self):
        return sum(
            reservation.arrived_people
            for reservation in self.reservations
        )