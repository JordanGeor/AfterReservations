
from threading import Thread

from kivy.clock import Clock
from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button

from services.api_client import APIClient, APIError
from services.night_service import NightService
from services.position_service import PositionService


class LoginScreen(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.pin = ""
        self.is_logging_in = False

        main_layout = BoxLayout(
            orientation="vertical",
            padding=40,
            spacing=15
        )

        main_layout.add_widget(
            Label(
                text="AFTER",
                font_size=38
            )
        )

        main_layout.add_widget(
            Label(
                text="ΚΩΔΙΚΟΣ ΠΡΟΣΒΑΣΗΣ",
                font_size=18,
                size_hint_y=None,
                height=40
            )
        )

        self.pin_label = Label(
            text="",
            font_size=32,
            size_hint_y=None,
            height=60
        )
        main_layout.add_widget(self.pin_label)

        keypad = BoxLayout(
            orientation="vertical",
            spacing=8
        )

        rows = [
            ["1", "2", "3"],
            ["4", "5", "6"],
            ["7", "8", "9"],
            ["C", "0", "⌫"]
        ]

        for row_values in rows:
            row = BoxLayout(spacing=8)

            for value in row_values:
                button = Button(
                    text=value,
                    font_size=24
                )
                button.bind(on_press=self.key_pressed)
                row.add_widget(button)

            keypad.add_widget(row)

        main_layout.add_widget(keypad)

        self.login_button = Button(
            text="ΕΙΣΟΔΟΣ",
            font_size=20,
            size_hint_y=None,
            height=60
        )
        self.login_button.bind(on_press=self.login)
        main_layout.add_widget(self.login_button)

        self.message_label = Label(
            text="",
            size_hint_y=None,
            height=40
        )
        main_layout.add_widget(self.message_label)

        self.add_widget(main_layout)

    def key_pressed(self, button):
        if self.is_logging_in:
            return

        value = button.text

        if value == "C":
            self.pin = ""
        elif value == "⌫":
            self.pin = self.pin[:-1]
        elif len(self.pin) < 4:
            self.pin += value

        self.update_pin_display()

    def update_pin_display(self):
        self.pin_label.text = "● " * len(self.pin)

    def login(self, instance):
        if self.is_logging_in:
            return

        if len(self.pin) != 4:
            self.message_label.text = "ΒΑΛΕ 4 ΨΗΦΙΑ"
            return

        self.is_logging_in = True
        self.login_button.disabled = True
        self.message_label.text = "ΣΥΝΔΕΣΗ..."

        pin = self.pin
        self.pin = ""
        self.update_pin_display()

        Thread(
            target=self._login_worker,
            args=(pin,),
            daemon=True
        ).start()

    
    def _login_worker(self, pin):
        api = APIClient()

        try:
            api.login(pin)

            user = api.get_me()

            # Φόρτωση θέσεων από το FastAPI.
            PositionService.load_positions_from_api(api)

            # Φόρτωση βραδιών και κρατήσεων
            # από το FastAPI, εκτός του UI thread.
            NightService.load_nights(
                api_client=api
            )

            Clock.schedule_once(
                lambda dt: self._login_success(api, user),
                0
            )

        except APIError as error:
            message = str(error)

            if error.status_code == 401:
                message = "ΛΑΘΟΣ ΚΩΔΙΚΟΣ"
            elif error.status_code == 403:
                message = "ΔΕΝ ΕΧΕΤΕ ΔΙΚΑΙΩΜΑ ΠΡΟΣΒΑΣΗΣ"
            elif error.status_code == 429:
                message = (
                    "ΠΟΛΛΕΣ ΠΡΟΣΠΑΘΕΙΕΣ. "
                    "ΔΟΚΙΜΑΣΕ ΑΡΓΟΤΕΡΑ"
                )

            Clock.schedule_once(
                lambda dt: self._login_failed(message),
                0
            )

        except Exception as error:
            print(
                "LOGIN / NIGHT LOADING ERROR:",
                repr(error),
                flush=True
            )

            Clock.schedule_once(
                lambda dt: self._login_failed(
                    "ΣΦΑΛΜΑ ΣΥΝΔΕΣΗΣ Ή ΦΟΡΤΩΣΗΣ"
                ),
                0
            )

    
    def _login_success(self, api, user):
        user_data = user.get("user", {})
        role = user_data.get("role")

        if role not in ("admin", "staff", "reception"):
            api.logout()
            self._login_failed("ΜΗ ΕΓΚΥΡΟΣ ΡΟΛΟΣ")
            return

        self.manager.api_client = api

        self.manager.current_user = {
            "id": user_data.get("id"),
            "name": user_data.get("name"),
            "role": role
        }

        self.message_label.text = ""
        self.is_logging_in = False
        self.login_button.disabled = False

        self.manager.current = role

    def _login_failed(self, message):
        self.message_label.text = message
        self.is_logging_in = False
        self.login_button.disabled = False
