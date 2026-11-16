
from threading import Thread

from kivy.clock import Clock
from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from widgets.hover_button import HoverButton as Button
from kivy.metrics import dp
from kivy.graphics import Color, RoundedRectangle
from kivy.utils import platform

from services.reservation_service import ReservationService
from services.api_client import APIError


class CheckScreen(Screen):


    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.return_screen = "reservations"
        self.reservation_service = ReservationService()
        self.reservation_id = None
        self.is_checking = False

        layout = BoxLayout(
            orientation="vertical",
            padding=dp(24),
            spacing=dp(16)
        )

        with layout.canvas.before:
            Color(0.07, 0.07, 0.09, 1)
            background = RoundedRectangle(
                pos=layout.pos,
                size=layout.size,
                radius=[dp(16)]
            )

        layout.bind(
            pos=lambda instance, value:
                setattr(background, "pos", value),
            size=lambda instance, value:
                setattr(background, "size", value)
        )

        self.title = Label(
            text="CHECK ΚΡΑΤΗΣΗΣ",
            font_size=dp(23),
            bold=True,
            color=(1, 1, 1, 1),
            size_hint_y=None,
            height=dp(65)
        )

        self.info_label = Label(
            text="",
            font_size=dp(17),
            color=(1, 1, 1, 1),
            halign="center",
            valign="middle"
        )

        self.info_label.bind(
            size=lambda instance, value:
                setattr(instance, "text_size", value)
        )

        self.amount_input = TextInput(
            hint_text="ΑΤΟΜΑ ΠΟΥ ΗΡΘΑΝ",
            multiline=False,
            input_filter="int",
            input_type="number" if platform == "android" else "text",
            hint_text_color=(0.65, 0.65, 0.68, 1),
            background_normal="",
            background_active="",
            background_color=(0, 0, 0, 0),
            cursor_color=(1, 1, 1, 1),
            halign="center",
            size_hint_y=None,
            height=dp(56),
            padding=[dp(12), dp(14), dp(12), dp(10)],
            font_name="Roboto",
            font_size=dp(22),
            foreground_color=(1, 1, 1, 1),
            disabled_foreground_color=(1, 1, 1, 1),
            selection_color=(0.35, 0.35, 0.40, 0.5)
        )

        input_container = BoxLayout(
            size_hint_y=None,
            height=dp(56),
            padding=[dp(2), 0, dp(2), 0]
        )

        with input_container.canvas.before:
            Color(0.16, 0.16, 0.18, 1)
            input_shape = RoundedRectangle(
                pos=input_container.pos,
                size=input_container.size,
                radius=[dp(12)]
            )

        input_container.bind(
            pos=lambda instance, value:
                setattr(input_shape, "pos", value),
            size=lambda instance, value:
                setattr(input_shape, "size", value)
        )

        input_container.add_widget(self.amount_input)

        def make_button(text, fill):

            button = Button(
                text=text,
                font_size=dp(16),
                bold=True,
                color=(1, 1, 1, 1),
                size_hint_y=None,
                height=dp(56),
                background_normal="",
                background_down="",
                background_color=(0, 0, 0, 0)
            )

            with button.canvas.before:
                fill_color = Color(*fill)
                shape = RoundedRectangle(
                    pos=button.pos,
                    size=button.size,
                    radius=[dp(12)]
                )

            button.bind(
                pos=lambda instance, value:
                    setattr(shape, "pos", value),
                size=lambda instance, value:
                    setattr(shape, "size", value)
            )

            def update_state(instance, state):
                if state == "down":
                    fill_color.rgba = (
                        fill[0] * 0.65,
                        fill[1] * 0.65,
                        fill[2] * 0.65,
                        fill[3]
                    )
                else:
                    fill_color.rgba = fill

            button.bind(state=update_state)

            return button

        self.check_button = make_button(
            "CHECK",
            (0.18, 0.42, 0.30, 1)
        )

        self.check_button.bind(
            on_press=self.check_people
        )

        back_button = make_button(
            "ΠΙΣΩ",
            (0.24, 0.24, 0.27, 1)
        )

        back_button.bind(
            on_press=self.go_back
        )

        self.message_label = Label(
            text="",
            font_size=dp(14),
            color=(1, 1, 1, 1),
            halign="center",
            valign="middle",
            size_hint_y=None,
            height=dp(65)
        )

        self.message_label.bind(
            size=lambda instance, value:
                setattr(instance, "text_size", value)
        )

        layout.add_widget(self.title)
        layout.add_widget(self.info_label)
        layout.add_widget(input_container)
        layout.add_widget(self.check_button)
        layout.add_widget(back_button)
        layout.add_widget(self.message_label)

        self.add_widget(layout)


    def load_reservation(self, reservation_id):
        self.reservation_id = reservation_id
        self.amount_input.text = ""
        self.message_label.text = ""

        self.refresh_info()

    def refresh_info(self):
        reservation = (
            self.reservation_service.get_reservation(
                self.manager,
                self.reservation_id
            )
        )

        if reservation is None:
            self.info_label.text = "RESERVATION NOT FOUND"
            return

        self.info_label.text = (
            f"{reservation.name}\n"
            f"{reservation.position}\n"
            f"CHECK: "
            f"{reservation.arrived_people}/"
            f"{reservation.people}\n"
            f"REMAINING: "
            f"{reservation.remaining_people}"
        )

    def check_people(self, instance):

        if self.is_checking:
            return

        amount_text = self.amount_input.text.strip()

        if not amount_text:
            self.message_label.text = "ENTER PEOPLE"
            return

        amount = int(amount_text)

        if amount <= 0:
            self.message_label.text = "INVALID CHECK"
            return

        api = getattr(self.manager, "api_client", None)
        night = getattr(self.manager, "current_night", None)

        if api is None:
            self.message_label.text = "SERVER CONNECTION REQUIRED"
            return

        if night is None:
            self.message_label.text = "NO NIGHT SELECTED"
            return

        if self.reservation_id is None:
            self.message_label.text = "NO RESERVATION SELECTED"
            return

        self.is_checking = True
        self.check_button.disabled = True
        self.message_label.text = "CHECKING..."

        Thread(
            target=self._check_people_worker,
            args=(
                api,
                night,
                self.reservation_id,
                amount
            ),
            daemon=True
        ).start()

    def _check_people_worker(
        self,
        api,
        night,
        reservation_id,
        amount
    ):

        try:
            api.check_in(
                night.id,
                reservation_id,
                amount
            )

        except Exception as error:
            print(
                "CHECK-IN ERROR:",
                repr(error),
                flush=True
            )

            if isinstance(error, APIError):
                message = str(error)

                if error.status_code == 401:
                    message = "SESSION EXPIRED"
                elif error.status_code == 403:
                    message = "CHECK-IN NOT PERMITTED"
                elif error.status_code == 404:
                    message = "RESERVATION NOT FOUND"
                elif error.status_code == 409:
                    message = "CHECK-IN NOT ALLOWED"
                elif error.status_code == 0:
                    message = (
                        "UNCERTAIN RESULT. "
                        "VERIFY BEFORE RETRYING"
                    )
            else:
                message = (
                    "UNCERTAIN RESULT. "
                    "VERIFY BEFORE RETRYING"
                )

            Clock.schedule_once(
                lambda dt, msg=message:
                self._check_failed(msg),
                0
            )
            return

        try:
            ReservationService.load_reservations(
                night,
                api_client=api
            )

        except Exception as error:
            print(
                "CHECK-IN REFRESH ERROR:",
                repr(error),
                flush=True
            )

            Clock.schedule_once(
                lambda dt:
                self._check_saved_with_warning(),
                0
            )
            return

        Clock.schedule_once(
            lambda dt:
            self._check_saved(),
            0
        )

    def _check_saved(self):

        self.is_checking = False
        self.check_button.disabled = False

        self.amount_input.text = ""
        self.message_label.text = "CHECK COMPLETED"

        self.refresh_info()

    def _check_saved_with_warning(self):

        self.is_checking = False
        self.check_button.disabled = False

        self.message_label.text = (
            "CHECK SAVED, BUT REFRESH FAILED"
        )

    def _check_failed(self, message):

        self.is_checking = False
        self.check_button.disabled = False

        self.message_label.text = message

    def go_back(self, instance):

        if self.is_checking:
            return

        self.manager.current = self.return_screen
