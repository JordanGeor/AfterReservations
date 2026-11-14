from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button

from services.reservation_service import ReservationService


class StaffScreen(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.reservation_service = ReservationService()

        self.main_layout = BoxLayout(
            orientation="vertical",
            padding=30,
            spacing=12
        )

        self.user_label = Label(
            text="STAFF",
            font_size=16,
            size_hint_y=None,
            height=35
        )

        self.title = Label(
            text="AFTER",
            font_size=36,
            size_hint_y=None,
            height=60
        )

        self.night_label = Label(
            text="ΔΕΝ ΕΧΕΙ ΕΠΙΛΕΓΕΙ ΒΡΑΔΙΑ",
            font_size=18,
            size_hint_y=None,
            height=45
        )

        self.counter_label = Label(
            text="",
            font_size=17,
            size_hint_y=None,
            height=50
        )

        self.main_layout.add_widget(self.user_label)
        self.main_layout.add_widget(self.title)
        self.main_layout.add_widget(self.night_label)
        self.main_layout.add_widget(self.counter_label)

        self.add_menu_button(
            "ΝΕΑ ΒΡΑΔΙΑ",
            self.open_night
        )

        self.add_menu_button(
            "ΕΠΙΛΟΓΗ ΒΡΑΔΙΑΣ",
            self.select_night
        )

        self.add_menu_button(
            "ΠΡΟΣΘΗΚΗ ΚΡΑΤΗΣΗΣ",
            self.open_add
        )

        self.add_menu_button(
            "ΕΠΕΞΕΡΓΑΣΙΑ ΚΡΑΤΗΣΗΣ",
            self.open_edit_reservations
        )

        self.add_menu_button(
            "ΑΚΥΡΩΣΗ ΚΡΑΤΗΣΗΣ",
            self.open_cancel_reservations
        )

        self.add_menu_button(
            "CHECK",
            self.open_check_reservations
        )

        self.add_menu_button(
            "ΠΡΟΒΟΛΗ ΚΡΑΤΗΣΕΩΝ",
            self.open_view_reservations
        )

        self.add_menu_button(
            "ΑΠΟΣΥΝΔΕΣΗ",
            self.logout
        )

        self.add_widget(self.main_layout)

    def add_menu_button(self, text, callback):
        button = Button(
            text=text,
            font_size=18,
            size_hint_y=None,
            height=55
        )

        button.bind(on_press=callback)

        self.main_layout.add_widget(button)

    def on_pre_enter(self, *args):
        self.update_user()
        self.update_night()
        self.update_counters()

    def update_night(self):
        night = getattr(
            self.manager,
            "current_night",
            None
        )

        if night is None:
            self.night_label.text = (
                "ΔΕΝ ΕΧΕΙ ΕΠΙΛΕΓΕΙ ΒΡΑΔΙΑ"
            )
            return

        from datetime import datetime

        date = datetime.strptime(
            night.date,
            "%d/%m/%Y"
        )

        days = {
            0: "ΔΕΥΤΕΡΑ",
            1: "ΤΡΙΤΗ",
            2: "ΤΕΤΑΡΤΗ",
            3: "ΠΕΜΠΤΗ",
            4: "ΠΑΡΑΣΚΕΥΗ",
            5: "ΣΑΒΒΑΤΟ",
            6: "ΚΥΡΙΑΚΗ"
        }

        self.night_label.text = (
            f"{days[date.weekday()]} "
            f"{date.strftime('%d/%m/%Y')}"
        )

    def update_user(self):
        user = getattr(
            self.manager,
            "current_user",
            None
        )

        if user:
            self.user_label.text = (
                f'{user["name"]} • STAFF'
            )

    def update_counters(self):
        reservations, people, checked = (
            self.reservation_service.get_totals(self.manager)
        )

        self.counter_label.text = (
            f"ΚΡΑΤΗΣΕΙΣ: {reservations}     "
            f"ΑΤΟΜΑ: {people}     "
            f"CHECK: {checked}"
        )

    def open_night(self, instance):
        screen = self.manager.get_screen("new_night")
        screen.return_screen = "staff"

        self.manager.current = "new_night"

    def select_night(self, instance):
        screen = self.manager.get_screen("select_night")
        screen.return_screen = "staff"

        self.manager.current = "select_night"

    def open_add(self, instance):
        screen = self.manager.get_screen("add_reservation")
        screen.return_screen = "staff"

        self.manager.current = "add_reservation"

    def open_view_reservations(self, instance):
        screen = self.manager.get_screen("reservations")
        screen.return_screen = "staff"
        screen.mode = "view"

        self.manager.current = "reservations"


    def open_edit_reservations(self, instance):
        screen = self.manager.get_screen("reservations")
        screen.return_screen = "staff"
        screen.mode = "edit"

        self.manager.current = "reservations"


    def open_cancel_reservations(self, instance):
        screen = self.manager.get_screen("reservations")
        screen.return_screen = "staff"
        screen.mode = "cancel"

        self.manager.current = "reservations"


    def open_check_reservations(self, instance):
        screen = self.manager.get_screen("reservations")
        screen.return_screen = "staff"
        screen.mode = "check"

        self.manager.current = "reservations"

    def logout(self, instance):
        self.manager.current_user = None
        self.manager.current = "login"