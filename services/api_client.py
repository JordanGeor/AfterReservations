
import os
import requests


class APIError(Exception):
    def __init__(self, status_code, message):
        self.status_code = status_code
        super().__init__(message)


class APIClient:
    def __init__(self, base_url=None):

        self.base_url = (
            base_url or os.getenv(
                "AFTER_API_URL",
                "https://afterreservations.onrender.com"
            )
        ).rstrip("/")


        self.session = requests.Session()
        self.token = None

    def set_token(self, token):
        self.token = token

    def logout(self):
        self.token = None

    def request(self, method, endpoint, data=None):
        headers = {}

        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"

        try:
            response = self.session.request(
                method=method,
                url=f"{self.base_url}{endpoint}",
                json=data,
                headers=headers,
                timeout=15
            )
        except requests.RequestException as error:
            raise APIError(
                0,
                "ΑΔΥΝΑΜΙΑ ΣΥΝΔΕΣΗΣ ΜΕ ΤΟΝ SERVER"
            ) from error

        try:
            result = response.json()
        except ValueError:
            result = {}

        if not response.ok:
            detail = result.get(
                "detail", "ΣΦΑΛΜΑ ΕΠΙΚΟΙΝΩΝΙΑΣ"
            ) if isinstance(result, dict) else "ΣΦΑΛΜΑ ΕΠΙΚΟΙΝΩΝΙΑΣ"

            if isinstance(detail, list):
                detail = "ΜΗ ΕΓΚΥΡΑ ΔΕΔΟΜΕΝΑ"

            raise APIError(response.status_code, detail)

        return result

    def login(self, pin):
        result = self.request(
            "POST",
            "/auth/login",
            {"pin": pin}
        )

        token = result.get("access_token")
        if not token:
            raise APIError(0, "ΔΕΝ ΕΠΙΣΤΡΑΦΗΚΕ TOKEN")

        self.set_token(token)
        return result

    def get_me(self):
        return self.request("GET", "/auth/me")


    def get_users(self):
        return self.request("GET", "/users")

    def create_user(self, name, pin, role):
        return self.request(
            "POST",
            "/users",
            {
                "name": name,
                "pin": pin,
                "role": role
            }
        )


    def get_user(self, user_id):
        result = self.get_users()

        for user in result.get("users", []):
            if user.get("id") == user_id:
                return user

        return None

    def update_user(self, user_id, name, pin, role):
        return self.request(
            "PATCH",
            f"/users/{user_id}",
            {
                "name": name,
                "pin": pin,
                "role": role
            }
        )

    def delete_user(self, user_id):
        return self.request("DELETE", f"/users/{user_id}")

    def get_nights(self):
        return self.request("GET", "/nights")


    def create_night(self, date_string):
        return self.request(
            "POST",
            "/nights",
            {"date": date_string}
        )

    def get_reservations(self, night_id):
        return self.request(
            "GET", f"/nights/{night_id}/reservations"
        )

    def create_reservation(self, night_id, data):
        return self.request(
            "POST", f"/nights/{night_id}/reservations", data
        )

    def update_reservation(self, night_id, reservation_id, data):
        return self.request(
            "PUT",
            f"/nights/{night_id}/reservations/{reservation_id}",
            data
        )

    def cancel_reservation(self, night_id, reservation_id):
        return self.request(
            "DELETE",
            f"/nights/{night_id}/reservations/{reservation_id}"
        )

    def check_in(self, night_id, reservation_id, amount):
        return self.request(
            "PATCH",
            f"/nights/{night_id}/reservations/{reservation_id}/check-in",
            {"amount": amount}
        )


    def get_settings(self):
        return self.request("GET", "/settings")

    def get_positions(self):
        return self.request("GET", "/positions")

    def create_position(self, name, capacity=0):
        return self.request(
            "POST",
            "/positions",
            {"name": name, "capacity": capacity}
        )

    def update_position(self, position_id, name, capacity):
        return self.request(
            "PUT",
            f"/positions/{position_id}",
            {"name": name, "capacity": capacity}
        )

    def delete_position(self, position_id):
        return self.request(
            "DELETE",
            f"/positions/{position_id}"
        )


    def update_settings(self, data):
        return self.request(
            "PATCH",
            "/settings",
            data
        )
