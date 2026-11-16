from fastapi import FastAPI, HTTPException, Request, Depends
from pydantic import BaseModel, Field, StrictBool, ConfigDict, model_validator

from firebase_service import FirebaseService
from auth_service import AuthService
from user_service import UserService
from login_protection import LoginProtection
from auth_dependencies import get_current_user, require_roles
from night_service import NightService, NightAlreadyExistsError
from reservation_service import ReservationService
from settings_service import SettingsService
from position_service import PositionService
from reservation_models import (
    ReservationCreate,
    ReservationUpdate,
    ReservationCheckIn
)


app = FastAPI(
    title="AfterReservations API",
    version="1.0.0"
)


class LoginRequest(BaseModel):
    pin: str = Field(pattern=r"^[0-9]{4}$")


class UserCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    pin: str = Field(pattern=r"^[0-9]{4}$")
    role: str = Field(pattern=r"^(admin|staff|reception)$")



class UserUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    pin: str = Field(default="", pattern=r"^([0-9]{4})?$")
    role: str = Field(pattern=r"^(admin|staff|reception)$")


class SettingsUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    total_capacity: int | None = Field(
        default=None,
        ge=0
    )

    warning_percentage: int | None = Field(
        default=None,
        ge=1,
        le=100
    )

    hard_limit: StrictBool | None = None

    history_retention_days: int | None = Field(
        default=None,
        examples=[15],
        description="Επιτρεπόμενες ημέρες: 3, 7, 15, 30"
    )

    @model_validator(mode="after")
    def validate_settings(self):
        provided = self.model_fields_set

        if not provided:
            raise ValueError(
                "ΠΡΕΠΕΙ ΝΑ ΔΟΘΕΙ ΤΟΥΛΑΧΙΣΤΟΝ ΜΙΑ ΡΥΘΜΙΣΗ"
            )

        for field_name in provided:
            if getattr(self, field_name) is None:
                raise ValueError(
                    f"Η ΡΥΘΜΙΣΗ {field_name} ΔΕΝ ΜΠΟΡΕΙ ΝΑ ΕΙΝΑΙ NULL"
                )

        if (
            self.history_retention_days is not None
            and self.history_retention_days not in (3, 7, 15, 30)
        ):
            raise ValueError(
                "ΕΠΙΤΡΕΠΟΝΤΑΙ ΜΟΝΟ 3, 7, 15 Ή 30 ΗΜΕΡΕΣ"
            )

        return self

class PositionCapacityUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    capacity: int = Field(ge=0, strict=True)

class PositionCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    capacity: int = Field(default=0, ge=0, strict=True)


class PositionUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    capacity: int = Field(ge=0, strict=True)

@app.get("/")
def home():
    return {
        "app": "AfterReservations",
        "status": "running"
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/test-firestore")
def test_firestore():
    db = FirebaseService.get_db()
    documents = list(
        db.collection("nights").limit(1).stream()
    )

    return {
        "firestore": "connected",
        "nights_found": len(documents)
    }


@app.post("/auth/login")
def login(data: LoginRequest, request: Request):
    client_ip = (
        request.client.host
        if request.client
        else "unknown"
    )

    if LoginProtection.is_blocked(client_ip):
        raise HTTPException(
            status_code=429,
            detail="ΠΟΛΛΕΣ ΑΠΟΤΥΧΗΜΕΝΕΣ ΠΡΟΣΠΑΘΕΙΕΣ"
        )

    user = AuthService.authenticate_pin(data.pin)

    if user is None:
        LoginProtection.record_failure(client_ip)

        raise HTTPException(
            status_code=401,
            detail="ΛΑΘΟΣ ΚΩΔΙΚΟΣ"
        )

    if user["role"] not in ("admin", "staff", "reception"):
        raise HTTPException(
            status_code=403,
            detail="ΜΗ ΕΓΚΥΡΟΣ ΡΟΛΟΣ ΧΡΗΣΤΗ"
        )

    token = AuthService.create_access_token(user["id"])

    LoginProtection.clear_failures(client_ip)

    return {
        "access_token": token,
        "token_type": "bearer",
        "user": user
    }


@app.get("/auth/me")
def get_my_profile(
    current_user: dict = Depends(get_current_user)
):
    return {
        "user": current_user
    }


@app.get("/users")
def get_users(
    current_user: dict = Depends(require_roles("admin"))
):
    return {
        "users": UserService.get_users()
    }


@app.post("/users", status_code=201)
def create_user(
    data: UserCreateRequest,
    current_user: dict = Depends(require_roles("admin"))
):
    try:
        user = UserService.add_user(
            name=data.name,
            pin=data.pin,
            role=data.role
        )

        return {"user": user}

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        ) from error



@app.delete("/users/{user_id}")
def delete_user_endpoint(
    user_id: str,
    current_user: dict = Depends(require_roles("admin"))
):
    try:
        result = UserService.delete_user(
            user_id=user_id,
            current_user_id=current_user["id"]
        )

        return result

    except ValueError as error:
        message = str(error)

        if message == "USER NOT FOUND":
            raise HTTPException(
                status_code=404,
                detail=message
            )

        raise HTTPException(
            status_code=400,
            detail=message
        )


@app.patch("/users/{user_id}")
def update_user_endpoint(
    user_id: str,
    data: UserUpdateRequest,
    current_user: dict = Depends(require_roles("admin"))
):
    try:
        user = UserService.update_user(
            user_id=user_id,
            name=data.name,
            pin=data.pin,
            role=data.role,
            current_user_id=current_user["id"]
        )

        return {"user": user}

    except ValueError as error:
        message = str(error)

        if message == "USER NOT FOUND":
            raise HTTPException(
                status_code=404,
                detail=message
            )

        raise HTTPException(
            status_code=400,
            detail=message
        )


@app.get("/admin/test")
def admin_test(
    current_user: dict = Depends(require_roles("admin"))
):
    return {
        "message": "ADMIN ACCESS GRANTED",
        "user": current_user["name"],
        "role": current_user["role"]
    }


@app.get("/nights")
def get_nights(
    current_user: dict = Depends(
        require_roles("admin", "staff", "reception")
    )
):
    nights = NightService.list_nights()

    return {
        "nights": nights,
        "count": len(nights)
    }

@app.post("/nights", status_code=201)
def create_night(
    payload: dict,
    current_user: dict = Depends(
        require_roles("admin", "staff")
    )
):
    date_string = payload.get("date")

    if not isinstance(date_string, str):
        raise HTTPException(
            status_code=422,
            detail="ΑΠΑΙΤΕΙΤΑΙ ΕΓΚΥΡΗ ΗΜΕΡΟΜΗΝΙΑ"
        )

    try:
        night = NightService.create_night(date_string)

    except NightAlreadyExistsError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error)
        )

    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error)
        )

    return night


@app.get("/nights/{night_id}/reservations")
def get_reservations(
    night_id: str,
    current_user: dict = Depends(
        require_roles("admin", "staff", "reception")
    )
):
    reservations = ReservationService.list_reservations(night_id)

    if reservations is None:
        raise HTTPException(
            status_code=404,
            detail="Η ΒΡΑΔΙΑ ΔΕΝ ΒΡΕΘΗΚΕ"
        )

    return {
        "night_id": night_id,
        "reservations": reservations,
        "count": len(reservations)
    }


@app.post("/nights/{night_id}/reservations", status_code=201)
def create_reservation_endpoint(
    night_id: str,
    data: ReservationCreate,
    current_user: dict = Depends(
        require_roles("admin", "staff")
    )
):
    try:
        result = ReservationService.create_reservation(
            night_id=night_id,
            name=data.name,
            people=data.people,
            position=data.position,
            position_note=data.position_note
        )

        return {
            "message": "Η ΚΡΑΤΗΣΗ ΔΗΜΙΟΥΡΓΗΘΗΚΕ",
            "reservation": result
        }

    except ValueError as error:
        detail = str(error)

        if detail == "Η ΒΡΑΔΙΑ ΔΕΝ ΒΡΕΘΗΚΕ":
            raise HTTPException(
                status_code=404,
                detail=detail
            )

        if detail == "ΥΠΕΡΒΑΣΗ ΧΩΡΗΤΙΚΟΤΗΤΑΣ":
            raise HTTPException(
                status_code=409,
                detail=detail
            )

        raise HTTPException(
            status_code=400,
            detail=detail
        )


def handle_reservation_error(error):
    detail = str(error)

    if detail == "Η ΚΡΑΤΗΣΗ Ή Η ΒΡΑΔΙΑ ΔΕΝ ΒΡΕΘΗΚΕ":
        raise HTTPException(status_code=404, detail=detail)

    if detail in (
        "ΥΠΕΡΒΑΣΗ ΧΩΡΗΤΙΚΟΤΗΤΑΣ",
        "Η ΒΡΑΔΙΑ ΔΕΝ ΕΙΝΑΙ ΕΝΕΡΓΗ",
        "ΤΑ ΑΤΟΜΑ ΕΙΝΑΙ ΛΙΓΟΤΕΡΑ ΑΠΟ ΤΙΣ ΑΦΙΞΕΙΣ",
        "ΟΙ ΑΦΙΞΕΙΣ ΞΕΠΕΡΝΟΥΝ ΤΗΝ ΚΡΑΤΗΣΗ",
        "ΑΣΥΜΦΩΝΙΑ ΜΕΤΡΗΤΩΝ ΒΡΑΔΙΑΣ"
    ):
        raise HTTPException(status_code=409, detail=detail)

    raise HTTPException(status_code=400, detail=detail)


@app.put("/nights/{night_id}/reservations/{reservation_id}")
def update_reservation_endpoint(
    night_id: str,
    reservation_id: str,
    data: ReservationUpdate,
    current_user: dict = Depends(require_roles("admin", "staff"))
):
    try:
        result = ReservationService.update_reservation(
            night_id, reservation_id,
            data.name, data.people,
            data.position, data.position_note
        )
        return {"message": "Η ΚΡΑΤΗΣΗ ΕΝΗΜΕΡΩΘΗΚΕ", "reservation": result}
    except ValueError as error:
        handle_reservation_error(error)


@app.delete("/nights/{night_id}/reservations/{reservation_id}")
def cancel_reservation_endpoint(
    night_id: str,
    reservation_id: str,
    current_user: dict = Depends(require_roles("admin", "staff"))
):
    try:
        result = ReservationService.cancel_reservation(
            night_id, reservation_id
        )
        return {"message": "Η ΚΡΑΤΗΣΗ ΑΚΥΡΩΘΗΚΕ", "result": result}
    except ValueError as error:
        handle_reservation_error(error)


@app.patch("/nights/{night_id}/reservations/{reservation_id}/check-in")
def check_in_endpoint(
    night_id: str,
    reservation_id: str,
    data: ReservationCheckIn,
    current_user: dict = Depends(
        require_roles("admin", "staff", "reception")
    )
):
    try:
        result = ReservationService.check_in(
            night_id, reservation_id, data.amount
        )
        return {"message": "ΤΟ CHECK-IN ΟΛΟΚΛΗΡΩΘΗΚΕ", "result": result}
    except ValueError as error:
        handle_reservation_error(error)


@app.get("/settings")
def get_settings(
    current_user: dict = Depends(
        require_roles("admin", "staff", "reception")
    )
):
    return SettingsService.get_settings()


@app.patch("/settings")
def update_settings_endpoint(
    data: SettingsUpdateRequest,
    current_user: dict = Depends(
        require_roles("admin")
    )
):
    try:
        updates = data.model_dump(exclude_unset=True)

        updated_settings = SettingsService.update_settings(
            updates
        )

        return {
            "message": "ΟΙ ΡΥΘΜΙΣΕΙΣ ΕΝΗΜΕΡΩΘΗΚΑΝ",
            "settings": updated_settings
        }

    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error)
        )


@app.get("/positions")
def get_positions(
    current_user: dict = Depends(
        require_roles("admin", "staff", "reception")
    )
):
    return PositionService.get_positions()

@app.patch("/positions/{position_id}/capacity")
def update_position_capacity(
    position_id: str,
    request: PositionCapacityUpdateRequest,
    current_user: dict = Depends(require_roles("admin"))
):
    try:
        updated_position = PositionService.update_position_capacity(
            position_id,
            request.capacity
        )

        if updated_position is None:
            raise HTTPException(
                status_code=404,
                detail="Η ΘΕΣΗ ΔΕΝ ΒΡΕΘΗΚΕ"
            )

        return {
            "message": "Η ΧΩΡΗΤΙΚΟΤΗΤΑ ΘΕΣΗΣ ΕΝΗΜΕΡΩΘΗΚΕ",
            "position": updated_position
        }

    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error)
        )

@app.put("/positions/{position_id}")
def update_position_endpoint(
    position_id: str,
    request: PositionUpdateRequest,
    current_user: dict = Depends(require_roles("admin"))
):
    try:
        updated_position = PositionService.update_position(
            position_id=position_id,
            name=request.name,
            capacity=request.capacity
        )

        return {
            "message": "ΤΟ ΠΟΣΤΟ ΕΝΗΜΕΡΩΘΗΚΕ",
            "position": updated_position
        }

    except ValueError as error:
        message = str(error)

        if message == "ΤΟ ΠΟΣΤΟ ΔΕΝ ΒΡΕΘΗΚΕ":
            status_code = 404
        elif (
            message == "ΤΟ ΠΟΣΤΟ ΥΠΑΡΧΕΙ ΗΔΗ"
            or "ΧΡΗΣΙΜΟΠΟΙΕΙΤΑΙ ΣΕ ΚΡΑΤΗΣΕΙΣ" in message
            or message == "ΤΟ ΠΟΣΤΟ ΔΕΝ ΕΙΝΑΙ ΕΝΕΡΓΟ"
        ):
            status_code = 409
        else:
            status_code = 422

        raise HTTPException(
            status_code=status_code,
            detail=message
        ) from error


@app.delete("/positions/{position_id}")
def delete_position_endpoint(
    position_id: str,
    current_user: dict = Depends(require_roles("admin"))
):
    try:
        return PositionService.delete_position(position_id)

    except ValueError as error:
        message = str(error)

        if message == "ΤΟ ΠΟΣΤΟ ΔΕΝ ΒΡΕΘΗΚΕ":
            status_code = 404
        elif (
            "ΧΡΗΣΙΜΟΠΟΙΕΙΤΑΙ ΣΕ ΚΡΑΤΗΣΕΙΣ" in message
            or "ΔΕΝ ΕΙΝΑΙ ΕΝΕΡΓΟ" in message
            or "ΚΑΤΑΣΤΑΣΗ ΠΟΣΤΟΥ ΑΛΛΑΞΕ" in message
        ):
            status_code = 409
        else:
            status_code = 422

        raise HTTPException(
            status_code=status_code,
            detail=message
        ) from error


@app.post("/positions", status_code=201)
def create_position_endpoint(
    request: PositionCreateRequest,
    current_user: dict = Depends(require_roles("admin"))
):
    try:
        position = PositionService.create_position(
            name=request.name,
            capacity=request.capacity
        )

        return {
            "message": "ΤΟ ΠΟΣΤΟ ΠΡΟΣΤΕΘΗΚΕ",
            "position": position
        }

    except ValueError as error:
        raise HTTPException(
            status_code=409
            if str(error) == "ΤΟ ΠΟΣΤΟ ΥΠΑΡΧΕΙ ΗΔΗ"
            else 422,
            detail=str(error)
        )
