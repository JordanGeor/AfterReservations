
import uuid


class Reservation:

    def __init__(
        self,
        name,
        people,
        position,
        arrived_people=0,
        reservation_id=None,
        position_id=None,
        position_note=""
    ):
        self.id = reservation_id or str(uuid.uuid4())
        self.name = name.upper()
        self.people = people
        self.position = position.upper()
        self.position_id = position_id
        self.position_note = position_note
        self.arrived_people = arrived_people

    @property
    def remaining_people(self):
        return self.people - self.arrived_people

    @property
    def is_complete(self):
        return self.arrived_people >= self.people
