from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button


from services.reservation_service import ReservationService


class ReceptionScreen(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.reservation_service = ReservationService()

        layout = BoxLayout(
            orientation="vertical",
            padding=30,
            spacing=15
        )

        self.user_label = Label(
            text="RECEPTION",
            font_size=16,
            size_hint_y=None,
            height=35
        )

        title = Label(
            text="AFTER",
            font_size=36,
            size_hint_y=None,
            height=70
        )

        self.night_label = Label(
            text="ΤΡΕΧΟΥΣΑ ΒΡΑΔΙΑ",
            font_size=18,
            size_hint_y=None,
            height=45
        )

        self.counter_label = Label(
            text="",
            font_size=17,
            size_hint_y=None,
            height=55
        )

        select_night_button = Button(
            text="ΕΠΙΛΟΓΗ ΒΡΑΔΙΑΣ",
            font_size=18,
            size_hint_y=None,
            height=60
        )

        select_night_button.bind(
            on_press=self.select_night
        )

        check_button = Button(
            text="CHECK ΚΡΑΤΗΣΕΩΝ",
            font_size=22,
            size_hint_y=None,
            height=80
        )

        check_button.bind(
            on_press=self.open_reception_reservations
        )

        logout_button = Button(
            text="ΑΠΟΣΥΝΔΕΣΗ",
            size_hint_y=None,
            height=55
        )

        logout_button.bind(
            on_press=self.logout
        )

        layout.add_widget(self.user_label)
        layout.add_widget(title)
        layout.add_widget(self.night_label)
        layout.add_widget(self.counter_label)

        # Κενός χώρος ώστε το CHECK να είναι κεντρικό.
        layout.add_widget(Label(text=""))

        layout.add_widget(select_night_button)

        layout.add_widget(check_button)

        layout.add_widget(Label(text=""))

        layout.add_widget(logout_button)

        self.add_widget(layout)

    def on_pre_enter(self, *args):
        self.update_user()
        self.update_night()
        self.update_counters()


    def update_user(self):
        user = getattr(
            self.manager,
            "current_user",
            None
        )

        if user:
            self.user_label.text = (
                f'{user["name"]} • RECEPTION'
            )

    def update_counters(self):
        reservations, people, checked = (
            self.reservation_service.get_totals(self.manager)
        )

        self.counter_label.text = (
            f"ΚΡΑΤΗΣΕΙΣ: {reservations}\n"
            f"ΑΤΟΜΑ: {people}     "
            f"CHECK: {checked}"
        )

    def open_reception_reservations(self, instance):
        screen = self.manager.get_screen("reservations")
        screen.return_screen = "reception"
        screen.mode = "check"

        self.manager.current = "reservations"

    def logout(self, instance):
        self.manager.current_user = None
        self.manager.current = "login"

    def select_night(self, instance):
        screen = self.manager.get_screen(
            "select_night"
        )

        screen.return_screen = "reception"

        self.manager.current = "select_night"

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

        try:
            date = datetime.strptime(
                night.date,
                "%Y-%m-%d"
            )
        except ValueError:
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
            f"{date.strftime('%d-%m-%Y')}"
        )