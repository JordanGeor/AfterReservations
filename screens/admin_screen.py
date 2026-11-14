from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button

from services.reservation_service import ReservationService


class AdminScreen(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.reservation_service = ReservationService()

        self.main_layout = BoxLayout(
            orientation="vertical",
            padding=25,
            spacing=10
        )

        self.user_label = Label(
            text="ADMIN",
            font_size=16,
            size_hint_y=None,
            height=30
        )

        title = Label(
            text="AFTER",
            font_size=36,
            size_hint_y=None,
            height=55
        )

        self.night_label = Label(
            text="ΔΕΝ ΕΧΕΙ ΕΠΙΛΕΓΕΙ ΒΡΑΔΙΑ",
            font_size=17,
            size_hint_y=None,
            height=40
        )

        self.counter_label = Label(
            text="",
            font_size=16,
            size_hint_y=None,
            height=45
        )

        self.main_layout.add_widget(self.user_label)
        self.main_layout.add_widget(title)
        self.main_layout.add_widget(self.night_label)
        self.main_layout.add_widget(self.counter_label)

        # Κρατήσεις

        self.add_button(
            "ΝΕΑ ΒΡΑΔΙΑ",
            self.open_night
        )

        self.add_button(
            "ΕΠΙΛΟΓΗ ΒΡΑΔΙΑΣ",
            self.select_night
        )

        self.add_button(
            "ΚΡΑΤΗΣΕΙΣ",
            self.open_view_reservations
        )

        self.add_button(
            "ΠΡΟΣΘΗΚΗ ΚΡΑΤΗΣΗΣ",
            self.open_add
        )

        self.add_button(
            "ΕΠΕΞΕΡΓΑΣΙΑ ΚΡΑΤΗΣΗΣ",
            self.open_edit_reservations
        )

        self.add_button(
            "ΑΚΥΡΩΣΗ ΚΡΑΤΗΣΗΣ",
            self.open_cancel_reservations
        )

        self.add_button(
            "CHECK",
            self.open_check_reservations
        )

        # Admin functions

        self.add_button(
            "ΧΡΗΣΤΕΣ & ΡΟΛΟΙ",
            self.open_users
        )

        self.add_button(
            "ΠΟΣΤΑ",
            self.open_positions
        )

        self.add_button(
            "ΧΩΡΗΤΙΚΟΤΗΤΑ & ΟΡΙΑ",
            self.open_capacity
        )

        self.add_button(
            "ΙΣΤΟΡΙΚΟ",
            self.open_history
        )

        self.add_button(
            "ΑΠΟΣΥΝΔΕΣΗ",
            self.logout
        )

        self.add_widget(self.main_layout)

    def add_button(self, text, callback):
        button = Button(
            text=text,
            font_size=17,
            size_hint_y=None,
            height=52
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
                f'{user["name"]} • ADMIN'
            )

    def update_counters(self):
        reservations, people, checked = (
            self.reservation_service.get_totals(self.manager)
        )

        self.counter_label.text = (
            f"ΚΡΑΤΗΣΕΙΣ: {reservations}   "
            f"ΑΤΟΜΑ: {people}   "
            f"CHECK: {checked}"
        )

    def open_night(self, instance):
        screen = self.manager.get_screen("new_night")
        screen.return_screen = "admin"

        self.manager.current = "new_night"

    def select_night(self, instance):
        screen = self.manager.get_screen("select_night")
        screen.return_screen = "admin"

        self.manager.current = "select_night"

    def open_view_reservations(self, instance):
        screen = self.manager.get_screen(
            "reservations"
        )

        screen.return_screen = "admin"
        screen.mode = "view"

        self.manager.current = "reservations"

    def open_edit_reservations(self, instance):
        screen = self.manager.get_screen(
            "reservations"
        )

        screen.return_screen = "admin"
        screen.mode = "edit"

        self.manager.current = "reservations"


    def open_cancel_reservations(self, instance):
        screen = self.manager.get_screen(
            "reservations"
        )

        screen.return_screen = "admin"
        screen.mode = "cancel"

        self.manager.current = "reservations"

    def open_check_reservations(self, instance):
        screen = self.manager.get_screen(
            "reservations"
        )

        screen.return_screen = "admin"
        screen.mode = "check"

        self.manager.current = "reservations"

    def open_add(self, instance):
        screen = self.manager.get_screen("add_reservation")
        screen.return_screen = "admin"

        self.manager.current = "add_reservation"

    def open_users(self, instance):
        self.manager.current = "users"

    def open_capacity(self, instance):
        self.manager.current = "capacity"

    def open_history(self, instance):
        self.manager.current = "history"

    def logout(self, instance):
        self.manager.current_user = None
        self.manager.current = "login"

    def open_positions(self, instance):
        self.manager.current = "positions"