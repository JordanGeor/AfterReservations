
from pydantic import BaseModel, Field, StrictInt, field_validator


class ReservationCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    people: StrictInt = Field(ge=1)
    position: str = Field(min_length=1, max_length=100)
    position_note: str = Field(default="", max_length=200)

    @field_validator("name", "position")
    @classmethod
    def validate_text(cls, value):
        value = value.strip()

        if not value:
            raise ValueError(
                "ΤΟ ΠΕΔΙΟ ΔΕΝ ΜΠΟΡΕΙ ΝΑ ΕΙΝΑΙ ΚΕΝΟ"
            )

        return value

    @field_validator("position_note")
    @classmethod
    def validate_position_note(cls, value):
        return value.strip().upper()


class ReservationUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    people: StrictInt = Field(ge=1)
    position: str = Field(min_length=1, max_length=100)
    position_note: str = Field(default="", max_length=200)

    @field_validator("name", "position")
    @classmethod
    def validate_required_text(cls, value):
        value = value.strip()

        if not value:
            raise ValueError(
                "ΤΟ ΠΕΔΙΟ ΔΕΝ ΜΠΟΡΕΙ ΝΑ ΕΙΝΑΙ ΚΕΝΟ"
            )

        return value

    @field_validator("position_note")
    @classmethod
    def validate_position_note(cls, value):
        return value.strip().upper()


class ReservationCheckIn(BaseModel):
    amount: StrictInt = Field(ge=1)
