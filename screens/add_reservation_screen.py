from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.spinner import Spinner
from kivy.uix.popup import Popup
from threading import Thread
from kivy.clock import Clock
from services.api_client import APIError

from widgets.uppercase_input import UppercaseTextInput
from services.reservation_service import ReservationService
from services.position_service import PositionService
from services.capacity_service import CapacityService

class AddReservationScreen(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.return_screen = "staff"

        self.reservation_service = ReservationService()

        layout = BoxLayout(
            orientation="vertical",
            padding=30,
            spacing=10
        )

        title = Label(
            text="ΠΡΟΣΘΗΚΗ ΚΡΑΤΗΣΗΣ",
            font_size=28,
            size_hint_y=None,
            height=60
        )

        name_label = Label(
            text="ΟΝΟΜΑ",
            size_hint_y=None,
            height=30
        )

        self.name_input = UppercaseTextInput(
            multiline=False,
            size_hint_y=None,
            height=50
        )

        people_label = Label(
            text="ΑΤΟΜΑ",
            size_hint_y=None,
            height=30
        )

        self.people_input = TextInput(
            multiline=False,
            input_filter="int",
            size_hint_y=None,
            height=50
        )

        position_label = Label(
            text="ΠΟΣΤΟ",
            size_hint_y=None,
            height=30
        )

        self.position_spinner = Spinner(
            text="ΕΠΙΛΕΞΕ ΠΟΣΤΟ",
            values=(),
            size_hint_y=None,
            height=50
        )

        
        position_note_label = Label(
            text="ΣΗΜΕΙΩΣΗ ΠΟΣΤΟΥ (ΠΡΟΑΙΡΕΤΙΚΟ)",
            size_hint_y=None,
            height=30
        )

        self.position_note_input = UppercaseTextInput(
            hint_text="Π.Χ. 12 Ή ΔΙΠΛΑ ΣΤΗΝ ΠΙΣΤΑ",
            multiline=False,
            size_hint_y=None,
            height=50
        )


        self.message_label = Label(
            text="",
            size_hint_y=None,
            height=40
        )

        self.save_button = Button(
            text="ΑΠΟΘΗΚΕΥΣΗ",
            size_hint_y=None,
            height=55
        )

        self.is_saving = False

        self.save_button.bind(
            on_press=self.save_reservation
        )

        back_button = Button(
            text="ΠΙΣΩ",
            size_hint_y=None,
            height=55
        )

        back_button.bind(
            on_press=self.go_back
        )

        layout.add_widget(title)

        layout.add_widget(name_label)
        layout.add_widget(self.name_input)

        layout.add_widget(people_label)
        layout.add_widget(self.people_input)

        layout.add_widget(position_label)
        layout.add_widget(self.position_spinner)

        layout.add_widget(position_note_label)
        layout.add_widget(self.position_note_input)

        layout.add_widget(self.message_label)

        layout.add_widget(self.save_button)
        layout.add_widget(back_button)

        self.add_widget(layout)

    
    def on_pre_enter(self, *args):

        self.name_input.text = ""
        self.people_input.text = ""
        self.position_note_input.text = ""

        self.position_spinner.text = "ΕΠΙΛΕΞΕ ΠΟΣΤΟ"
        self.position_spinner.values = ()

        self.message_label.text = ""

        self.load_positions_from_api()

    
    def load_positions_from_api(self):
        api = getattr(self.manager, "api_client", None)

        if api is None:
            self.message_label.text = "ΑΠΑΙΤΕΙΤΑΙ ΣΥΝΔΕΣΗ"
            return

        self.position_spinner.disabled = True
        self.save_button.disabled = True
        self.message_label.text = "ΦΟΡΤΩΣΗ ΠΟΣΤΩΝ..."

        Thread(
            target=self._load_positions_worker,
            args=(api,),
            daemon=True
        ).start()

    
    def _load_positions_worker(self, api):
        try:
            # Φόρτωση πόστων μέσω FastAPI
            PositionService.load_positions_from_api(api)

            # Φόρτωση χωρητικότητας μέσω FastAPI
            CapacityService.load_settings_from_api(api)

        except Exception as error:
            print(
                "LOAD RESERVATION SETTINGS ERROR:",
                repr(error),
                flush=True
            )

            Clock.schedule_once(
                lambda dt: self._load_positions_failed(),
                0
            )
            return

        Clock.schedule_once(
            lambda dt: self._load_positions_success(),
            0
        )


    def _load_positions_success(self):
        self.load_positions()
        self.position_spinner.disabled = False
        self.save_button.disabled = False
        self.message_label.text = ""

    def _load_positions_failed(self):
        self.position_spinner.disabled = True
        self.save_button.disabled = True
        self.message_label.text = "ΑΔΥΝΑΜΙΑ ΦΟΡΤΩΣΗΣ ΠΟΣΤΩΝ"


    def load_positions(self):

        positions = PositionService.get_positions()

        self.position_spinner.values = tuple(
            position.name
            for position in positions
        )

    def save_reservation(self, instance):

        name = self.name_input.text.strip()
        people_text = self.people_input.text.strip()
        position = self.position_spinner.text
        position_note = self.position_note_input.text.strip().upper()

        if not name:
            self.message_label.text = (
                "ΓΡΑΨΕ ΟΝΟΜΑ"
            )
            return

        if not people_text:
            self.message_label.text = (
                "ΓΡΑΨΕ ΑΡΙΘΜΟ ΑΤΟΜΩΝ"
            )
            return

        if position == "ΕΠΙΛΕΞΕ ΠΟΣΤΟ":
            self.message_label.text = (
                "ΕΠΙΛΕΞΕ ΠΟΣΤΟ"
            )
            return

        people = int(people_text)

        if people <= 0:
            self.message_label.text = (
                "ΜΗ ΕΓΚΥΡΟΣ ΑΡΙΘΜΟΣ ΑΤΟΜΩΝ"
            )
            return

        capacity_result = (
            self.reservation_service.check_capacity(
                self.manager,
                people,
                position
            )
        )

        # Δεν επιτρέπεται η κράτηση
        if not capacity_result["allowed"]:

            self.show_blocked_popup(
                capacity_result["message"]
            )

            return

        # Επιτρέπεται αλλά υπάρχει προειδοποίηση
        if capacity_result["warning"]:

            self.show_warning_popup(
                capacity_result["message"],
                name,
                people,
                position,
                position_note
            )

            return

        # Καμία προειδοποίηση
        self.complete_reservation(
            name,
            people,
            position,
            position_note
        )

    

    
    def complete_reservation(
        self,
        name,
        people,
        position,
        position_note
    ):
        if self.is_saving:
            return

        manager = self.manager
        api = getattr(manager, "api_client", None)
        night = getattr(manager, "current_night", None)

        if api is None:
            self.message_label.text = "ΑΠΑΙΤΕΙΤΑΙ ΣΥΝΔΕΣΗ"
            return

        if night is None:
            self.message_label.text = "ΔΕΝ ΕΧΕΙ ΕΠΙΛΕΓΕΙ ΒΡΑΔΙΑ"
            return

        self.is_saving = True
        self.save_button.disabled = True
        self.message_label.text = "ΑΠΟΘΗΚΕΥΣΗ..."

        data = {
            "name": name,
            "people": people,
            "position": position,
            "position_note": position_note
        }

        Thread(
            target=self._save_reservation_worker,
            args=(api, night, data),
            daemon=True
        ).start()

    
    def _save_reservation_worker(self, api, night, data):
        try:
            response = api.create_reservation(
                night.id,
                data
            )
        except Exception as error:
            print("CREATE RESERVATION ERROR:", repr(error), flush=True)

            if isinstance(error, APIError):
                message = str(error)

                if error.status_code == 409:
                    message = "Η ΚΡΑΤΗΣΗ ΔΕΝ ΕΠΙΤΡΕΠΕΤΑΙ"
                elif error.status_code == 401:
                    message = "Η ΣΥΝΔΕΣΗ ΕΧΕΙ ΛΗΞΕΙ"
                elif error.status_code == 403:
                    message = "ΔΕΝ ΕΧΕΤΕ ΔΙΚΑΙΩΜΑ ΠΡΟΣΘΗΚΗΣ"
            else:
                message = (
                    "ΑΒΕΒΑΙΟ ΑΠΟΤΕΛΕΣΜΑ. "
                    "ΕΛΕΓΞΕ ΤΙΣ ΚΡΑΤΗΣΕΙΣ ΠΡΙΝ ΞΑΝΑΔΟΚΙΜΑΣΕΙΣ"
                )

            Clock.schedule_once(
                lambda dt, msg=message: self._reservation_save_failed(msg),
                0
            )
            return

        try:
            ReservationService.load_reservations(
                night,
                api_client=api
            )
        except Exception as error:
            print("RESERVATION REFRESH ERROR:", repr(error), flush=True)

            Clock.schedule_once(
                lambda dt: self._reservation_saved_with_warning(),
                0
            )
            return

        Clock.schedule_once(
            lambda dt: self._reservation_saved(response),
            0
        )

    def _reservation_saved_with_warning(self):
        self.is_saving = False
        self.save_button.disabled = False
        self.message_label.text = (
            "Η ΚΡΑΤΗΣΗ ΑΠΟΘΗΚΕΥΤΗΚΕ. "
            "Η ΛΙΣΤΑ ΔΕΝ ΑΝΑΝΕΩΘΗΚΕ"
        )

        self.name_input.text = ""
        self.people_input.text = ""
        self.position_note_input.text = ""
        self.position_spinner.text = "ΕΠΙΛΕΞΕ ΠΟΣΤΟ"


    def _reservation_saved(self, response):
        self.is_saving = False
        self.save_button.disabled = False
        self.message_label.text = ""

        self.name_input.text = ""
        self.people_input.text = ""
        self.position_note_input.text = ""
        self.position_spinner.text = "ΕΠΙΛΕΞΕ ΠΟΣΤΟ"

        self.manager.current = self.return_screen

    def _reservation_save_failed(self, message):
        self.is_saving = False
        self.save_button.disabled = False
        self.message_label.text = message


    def show_warning_popup(
        self,
        message,
        name,
        people,
        position,
        position_note
    ):

        content = BoxLayout(
            orientation="vertical",
            padding=15,
            spacing=10
        )

        message_label = Label(
            text=message
        )

        buttons_layout = BoxLayout(
            orientation="horizontal",
            spacing=10,
            size_hint_y=None,
            height=55
        )

        cancel_button = Button(
            text="ΑΚΥΡΩΣΗ"
        )

        continue_button = Button(
            text="ΣΥΝΕΧΕΙΑ"
        )

        buttons_layout.add_widget(
            cancel_button
        )

        buttons_layout.add_widget(
            continue_button
        )

        content.add_widget(message_label)
        content.add_widget(buttons_layout)

        popup = Popup(
            title="ΠΡΟΕΙΔΟΠΟΙΗΣΗ",
            content=content,
            size_hint=(0.9, 0.55),
            auto_dismiss=False
        )

        cancel_button.bind(
            on_press=popup.dismiss
        )

        def continue_reservation(instance):

            popup.dismiss()

            self.complete_reservation(
                name,
                people,
                position,
                position_note
            )

        continue_button.bind(
            on_press=continue_reservation
        )

        popup.open()


    def show_blocked_popup(self, message):

        content = BoxLayout(
            orientation="vertical",
            padding=15,
            spacing=10
        )

        message_label = Label(text=message)

        ok_button = Button(
            text="OK",
            size_hint_y=None,
            height=50
        )

        content.add_widget(message_label)
        content.add_widget(ok_button)

        popup = Popup(
            title="Η ΚΡΑΤΗΣΗ ΔΕΝ ΕΠΙΤΡΕΠΕΤΑΙ",
            content=content,
            size_hint=(0.85, 0.5),
            auto_dismiss=False
        )

        ok_button.bind(on_press=popup.dismiss)

        popup.open()


    def go_back(self, instance):
        self.manager.current = self.return_screen