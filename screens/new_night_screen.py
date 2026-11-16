from threading import Thread
from kivy.clock import Clock
from services.api_client import APIError
from models.night import Night
from datetime import date

from kivy.metrics import dp
from kivy.graphics import Color, Rectangle, RoundedRectangle
from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from widgets.hover_button import HoverButton as Button

from services.night_service import NightService
from screens.calendar_popup import CalendarPopup


class NewNightScreen(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.return_screen = "staff"
        self.selected_date = date.today()
        self.is_creating = False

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

        layout = BoxLayout(
            orientation="vertical",
            padding=[dp(20), dp(24), dp(20), dp(20)],
            spacing=dp(14)
        )

        title = Label(
            text="ΝΕΑ ΒΡΑΔΙΑ",
            font_size=dp(28),
            bold=True,
            color=(1, 1, 1, 1),
            size_hint_y=None,
            height=dp(60)
        )
        layout.add_widget(title)

        layout.add_widget(
            Label(
                text="ΕΠΙΛΟΓΗ ΗΜΕΡΟΜΗΝΙΑΣ",
                font_size=dp(14),
                color=(0.7, 0.7, 0.7, 1),
                size_hint_y=None,
                height=dp(32)
            )
        )

        self.date_button = self._make_button(
            "",
            (0.16, 0.16, 0.18, 1)
        )
        self.date_button.bind(on_press=self.open_calendar)
        layout.add_widget(self.date_button)

        layout.add_widget(
            Label(size_hint_y=1)
        )

        self.message_label = Label(
            text="",
            font_size=dp(14),
            color=(1, 0.55, 0.55, 1),
            size_hint_y=None,
            height=dp(55),
            halign="center",
            valign="middle"
        )
        self.message_label.bind(
            size=lambda widget, size:
            setattr(widget, "text_size", size)
        )
        layout.add_widget(self.message_label)

        self.create_button = self._make_button(
            "ΔΗΜΙΟΥΡΓΙΑ ΒΡΑΔΙΑΣ",
            (0.24, 0.24, 0.27, 1)
        )
        self.create_button.bind(on_press=self.create_night)
        layout.add_widget(self.create_button)

        back_button = self._make_button(
            "ΠΙΣΩ",
            (0.17, 0.17, 0.19, 1)
        )
        back_button.bind(on_press=self.go_back)
        layout.add_widget(back_button)

        self.add_widget(layout)
        self.update_date_button()

    @staticmethod
    def _make_button(text, fill):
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
            Color(*fill)
            shape = RoundedRectangle(
                pos=button.pos,
                size=button.size,
                radius=[dp(12)]
            )

        button.bind(
            pos=lambda widget, value:
            setattr(shape, "pos", value),
            size=lambda widget, value:
            setattr(shape, "size", value)
        )

        return button

    def _update_background(self, *args):
        self.background.pos = self.pos
        self.background.size = self.size

    def on_pre_enter(self, *args):
        self.message_label.text = ""
        self.set_today()

    def update_date_button(self):
        self.date_button.text = (
            "ΗΜΕΡΟΜΗΝΙΑ: "
            + self.selected_date.strftime("%d/%m/%Y")
        )

    def open_calendar(self, instance):
        popup = CalendarPopup(
            on_date_selected=self.set_selected_date,
            selected_date=self.selected_date
        )
        popup.open()

    def set_selected_date(self, selected_date):
        self.selected_date = selected_date
        self.update_date_button()
        self.message_label.text = ""

    def set_today(self, instance=None):
        self.selected_date = date.today()
        self.update_date_button()

    
    def create_night(self, instance):

        if self.is_creating:
            return

        if self.selected_date < date.today():
            self.message_label.text = (
                "ΔΕΝ ΕΠΙΤΡΕΠΕΤΑΙ ΠΑΛΑΙΟΤΕΡΗ ΗΜΕΡΟΜΗΝΙΑ"
            )
            return

        api = getattr(self.manager, "api_client", None)

        if api is None:
            self.message_label.text = "ΑΠΑΙΤΕΙΤΑΙ ΣΥΝΔΕΣΗ"
            return

        date_string = self.selected_date.strftime("%d/%m/%Y")

        # Προκαταρκτικός έλεγχος.
        # Ο οριστικός έλεγχος γίνεται στο backend.
        if NightService.night_exists(date_string):
            self.message_label.text = "Η ΒΡΑΔΙΑ ΥΠΑΡΧΕΙ ΗΔΗ"
            return

        self.is_creating = True
        self.create_button.disabled = True
        self.date_button.disabled = True
        self.message_label.text = "ΔΗΜΙΟΥΡΓΙΑ ΒΡΑΔΙΑΣ..."

        Thread(
            target=self._create_night_worker,
            args=(api, date_string),
            daemon=True
        ).start()

    
    def _create_night_worker(self, api, date_string):

        try:
            result = api.create_night(date_string)

        except Exception as error:
            print(
                "CREATE NIGHT ERROR:",
                repr(error),
                flush=True
            )

            if isinstance(error, APIError):
                message = str(error)

                if error.status_code == 401:
                    message = "Η ΣΥΝΔΕΣΗ ΕΧΕΙ ΛΗΞΕΙ"
                elif error.status_code == 403:
                    message = "ΔΕΝ ΕΧΕΤΕ ΔΙΚΑΙΩΜΑ ΔΗΜΙΟΥΡΓΙΑΣ"
                elif error.status_code == 409:
                    message = "Η ΒΡΑΔΙΑ ΥΠΑΡΧΕΙ ΗΔΗ"
                elif error.status_code == 0:
                    message = (
                        "ΑΒΕΒΑΙΟ ΑΠΟΤΕΛΕΣΜΑ. "
                        "ΕΛΕΓΞΕ ΤΙΣ ΒΡΑΔΙΕΣ ΠΡΙΝ ΞΑΝΑΔΟΚΙΜΑΣΕΙΣ"
                    )
            else:
                message = (
                    "ΑΒΕΒΑΙΟ ΑΠΟΤΕΛΕΣΜΑ. "
                    "ΕΛΕΓΞΕ ΤΙΣ ΒΡΑΔΙΕΣ ΠΡΙΝ ΞΑΝΑΔΟΚΙΜΑΣΕΙΣ"
                )

            Clock.schedule_once(
                lambda dt, msg=message:
                self._create_failed(msg),
                0
            )
            return

        try:
            night_id = result["id"]

            night = Night(
                date=date_string,
                night_id=night_id
            )

        except (KeyError, TypeError, ValueError) as error:
            print(
                "CREATE NIGHT RESPONSE ERROR:",
                repr(error),
                flush=True
            )

            Clock.schedule_once(
                lambda dt:
                self._create_failed(
                    "Η ΒΡΑΔΙΑ ΜΠΟΡΕΙ ΝΑ ΔΗΜΙΟΥΡΓΗΘΗΚΕ. "
                    "ΕΛΕΓΞΕ ΤΗ ΛΙΣΤΑ ΒΡΑΔΙΩΝ"
                ),
                0
            )
            return

        Clock.schedule_once(
            lambda dt, created_night=night:
            self._create_saved(created_night),
            0
        )

    def _create_saved(self, night):

        self.is_creating = False
        self.create_button.disabled = False
        self.date_button.disabled = False
        self.message_label.text = ""

        # Ενημερώνουμε την τοπική λίστα βραδιών.
        NightService._nights[night.date] = night

        self.manager.current_night = night
        self.manager.current = self.return_screen

    def _create_failed(self, message):

        self.is_creating = False
        self.create_button.disabled = False
        self.date_button.disabled = False
        self.message_label.text = message

    def go_back(self, instance):
        if self.is_creating:
            return

        self.manager.current = self.return_screen
