class Position:

    def __init__(
        self,
        name,
        capacity=0,
        position_id=None
    ):
        self.id = position_id
        self.name = name.upper()
        self.capacity = capacity