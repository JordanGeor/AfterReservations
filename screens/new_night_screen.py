from threading import Thread
from kivy.clock import Clock
from services.api_client import APIError
from models.night import Night
from datetime import date

from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button

from services.night_service import NightService
from screens.calendar_popup import CalendarPopup


class NewNightScreen(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.return_screen = "staff"
        self.selected_date = date.today()
        self.is_creating = False

        layout = BoxLayout(
            orientation="vertical",
            padding=40,
            spacing=15
        )

        title = Label(
            text="ΝΕΑ ΒΡΑΔΙΑ",
            font_size=30,
            size_hint_y=None,
            height=70
        )
        layout.add_widget(title)

        self.date_button = Button(
            text="",
            size_hint_y=None,
            height=60
        )
        self.date_button.bind(
            on_press=self.open_calendar
        )
        layout.add_widget(self.date_button)


        self.create_button = Button(
            text="ΔΗΜΙΟΥΡΓΙΑ ΒΡΑΔΙΑΣ",
            size_hint_y=None,
            height=65
        )
        self.create_button.bind(    
            on_press=self.create_night
        )
        layout.add_widget(self.create_button)

        self.message_label = Label(
            text="",
            size_hint_y=None,
            height=50
        )
        layout.add_widget(self.message_label)

        back_button = Button(
            text="ΠΙΣΩ",
            size_hint_y=None,
            height=55
        )
        back_button.bind(
            on_press=self.go_back
        )
        layout.add_widget(back_button)

        self.add_widget(layout)
        self.update_date_button()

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
