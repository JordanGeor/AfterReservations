
from threading import Thread

from pathlib import Path

from kivy.metrics import dp
from kivy.graphics import Color, Rectangle, RoundedRectangle
from kivy.uix.image import Image
from kivy.uix.anchorlayout import AnchorLayout
from kivy.clock import Clock
from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from widgets.hover_button import HoverButton as Button

from services.api_client import APIClient, APIError
from services.night_service import NightService
from services.position_service import PositionService


class LoginScreen(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.pin = ""
        self.is_logging_in = False

        # Μαύρο φόντο
        with self.canvas.before:
            Color(0.035, 0.035, 0.035, 1)
            self.background = Rectangle(
                pos=self.pos,
                size=self.size
            )

        self.bind(
            pos=self._update_background,
            size=self._update_background
        )

        main_layout = BoxLayout(
            orientation="vertical",
            padding=[dp(22), dp(15), dp(22), dp(20)],
            spacing=dp(12)
        )

        # Λογότυπο AFTER
        logo_path = (
            Path(__file__).resolve().parent.parent
            / "assets" / "after.png"
        )

        logo_container = AnchorLayout(
            size_hint_y=0.35
        )

        logo = Image(
            source=str(logo_path),
            fit_mode="contain",
            size_hint=(0.85, 0.85)
        )

        logo_container.add_widget(logo)
        main_layout.add_widget(logo_container)

        # Τίτλος PIN
        main_layout.add_widget(
            Label(
                text="ΚΩΔΙΚΟΣ ΠΡΟΣΒΑΣΗΣ",
                font_size=dp(17),
                bold=True,
                color=(1, 1, 1, 1),
                size_hint_y=None,
                height=dp(32)
            )
        )

        # Ένδειξη PIN
        self.pin_label = Label(
            text="",
            font_size=dp(30),
            color=(1, 1, 1, 1),
            size_hint_y=None,
            height=dp(42)
        )
        main_layout.add_widget(self.pin_label)

        # Αριθμητικό πληκτρολόγιο
        keypad = BoxLayout(
            orientation="vertical",
            spacing=dp(8),
            size_hint_y=0.55
        )

        rows = [
            ["1", "2", "3"],
            ["4", "5", "6"],
            ["7", "8", "9"],
            ["C", "0", "DEL"]
        ]

        for row_values in rows:
            row = BoxLayout(spacing=dp(8))

            for value in row_values:
                button = Button(
                    text=value,
                    font_size=dp(25),
                    bold=True,
                    background_normal="",
                    background_color=(0.16, 0.16, 0.16, 1),
                    color=(1, 1, 1, 1)
                )

                self._round_button(
                    button,
                    (0.16, 0.16, 0.16, 1)
                )

                button.key_value = value

                if value == "DEL":
                    button.text = ""

                    backspace_icon = Image(
                        source=str(
                            Path(__file__).resolve().parent.parent
                            / "assets" / "backspace.png"
                        ),
                        fit_mode="contain",
                        size_hint=(None, None),
                        size=(dp(32), dp(32))
                    )

                    button.add_widget(backspace_icon)

                    button.bind(
                        pos=lambda instance, pos, icon=backspace_icon:
                            setattr(icon, "center", instance.center),
                        size=lambda instance, size, icon=backspace_icon:
                            setattr(icon, "center", instance.center)
                    )

                    backspace_icon.center = button.center

                button.bind(on_press=self.key_pressed)
                row.add_widget(button)
            keypad.add_widget(row)

        main_layout.add_widget(keypad)

        # Κουμπί σύνδεσης
        self.login_button = Button(
            text="ΕΙΣΟΔΟΣ",
            font_size=dp(19),
            bold=True,
            size_hint_y=None,
            height=dp(58),
            background_normal="",
            background_color=(0.88, 0.88, 0.88, 1),
            color=(0.05, 0.05, 0.05, 1)
        )

        self._round_button(
            self.login_button,
            (0.88, 0.88, 0.88, 1)
        )

        self.login_button.bind(on_press=self.login)
        main_layout.add_widget(self.login_button)

        self.message_label = Label(
            text="",
            font_size=dp(14),
            color=(1, 0.35, 0.35, 1),
            size_hint_y=None,
            height=dp(30)
        )
        main_layout.add_widget(self.message_label)

        self.add_widget(main_layout)

    @staticmethod
    def _round_button(button, fill):
        button.background_normal = ""
        button.background_down = ""
        button.background_color = (0, 0, 0, 0)

        with button.canvas.before:
            fill_color = Color(*fill)
            shape = RoundedRectangle(
                pos=button.pos,
                size=button.size,
                radius=[dp(12)]
            )

        def update_button_state(instance, state):
            if state == "down":
                fill_color.rgba = (
                    fill[0] * 0.65,
                    fill[1] * 0.65,
                    fill[2] * 0.65,
                    fill[3]
                )
            else:
                fill_color.rgba = fill

        button.bind(state=update_button_state)

        button.bind(
            pos=lambda widget, value: setattr(
                shape, "pos", value
            ),
            size=lambda widget, value: setattr(
                shape, "size", value
            )
        )

    def _update_background(self, *args):
        self.background.pos = self.pos
        self.background.size = self.size

    def key_pressed(self, button):
        if self.is_logging_in:
            return

        value = button.key_value

        if value == "C":
            self.pin = ""
        elif value == "DEL":
            self.pin = self.pin[:-1]
        elif value in "0123456789" and len(self.pin) < 4:
            self.pin += value

        self.update_pin_display()

    def update_pin_display(self):
        self.pin_label.text = "* " * len(self.pin)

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
