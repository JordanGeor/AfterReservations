from datetime import datetime
from threading import Thread
from kivy.clock import Clock
from services.api_client import APIError

from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup
from kivy.uix.spinner import Spinner

from services.history_service import HistoryService


class HistoryScreen(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.is_saving_retention = False
        self.is_loading_retention = False

        main_layout = BoxLayout(
            orientation="vertical",
            padding=25,
            spacing=10
        )

        header = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=60,
            spacing=10
        )

        title = Label(
            text="ΙΣΤΟΡΙΚΟ",
            font_size=28
        )

        self.settings_button = Button(
            text="ΡΥΘΜΙΣΕΙΣ",
            size_hint_x=None,
            width=130
        )

        self.settings_button.bind(
            on_press=self.open_settings
        )

        header.add_widget(title)
        header.add_widget(
            self.settings_button
        )

        self.retention_label = Label(
            text="",
            size_hint_y=None,
            height=35,
            font_size=14
        )

        self.scroll = ScrollView()

        self.nights_layout = BoxLayout(
            orientation="vertical",
            spacing=8,
            size_hint_y=None
        )

        self.nights_layout.bind(
            minimum_height=self.nights_layout.setter(
                "height"
            )
        )

        self.scroll.add_widget(
            self.nights_layout
        )

        back_button = Button(
            text="ΠΙΣΩ",
            font_size=17,
            size_hint_y=None,
            height=55
        )

        back_button.bind(
            on_press=self.go_back
        )

        main_layout.add_widget(header)
        main_layout.add_widget(
            self.retention_label
        )
        main_layout.add_widget(self.scroll)
        main_layout.add_widget(back_button)

        self.add_widget(main_layout)

    
    def on_pre_enter(self, *args):

        # Δεν εκτελούμε διαγραφή ιστορικού.
        self.refresh_history()

        self.load_retention_from_api()


    def load_retention_from_api(self):

        if self.is_loading_retention:
            return

        api = getattr(self.manager, "api_client", None)

        if api is None:
            self.retention_label.text = "ΑΠΑΙΤΕΙΤΑΙ ΣΥΝΔΕΣΗ"
            return

        self.is_loading_retention = True
        self.settings_button.disabled = True
        self.retention_label.text = "ΦΟΡΤΩΣΗ ΡΥΘΜΙΣΕΩΝ..."

        Thread(
            target=self._load_retention_worker,
            args=(api,),
            daemon=True
        ).start()

    def _load_retention_worker(self, api):

        try:
            settings = api.get_settings()

            days = settings["history_retention_days"]

            if days not in HistoryService.RETENTION_OPTIONS.values():
                raise ValueError(
                    "ΜΗ ΕΓΚΥΡΗ ΔΙΑΡΚΕΙΑ ΙΣΤΟΡΙΚΟΥ"
                )

        except Exception as error:

            message = str(error)

            if isinstance(error, APIError):
                if error.status_code == 401:
                    message = "Η ΣΥΝΔΕΣΗ ΕΧΕΙ ΛΗΞΕΙ"
                elif error.status_code == 403:
                    message = "ΔΕΝ ΕΧΕΤΕ ΔΙΚΑΙΩΜΑ ΠΡΟΣΒΑΣΗΣ"

            Clock.schedule_once(
                lambda dt, msg=message:
                self._load_retention_failed(msg),
                0
            )
            return

        Clock.schedule_once(
            lambda dt, value=days:
            self._load_retention_success(value),
            0
        )

    def _load_retention_success(self, days):

        HistoryService.retention_days = days

        self.is_loading_retention = False
        self.settings_button.disabled = False

        self.refresh_history()

    def _load_retention_failed(self, message):

        self.is_loading_retention = False
        self.settings_button.disabled = True

        self.retention_label.text = (
            f"ΣΦΑΛΜΑ ΦΟΡΤΩΣΗΣ: {message}"
        )


    def refresh_history(self):

        self.nights_layout.clear_widgets()

        retention = (
            HistoryService.get_retention_option()
        )

        self.retention_label.text = (
            f"ΔΙΑΤΗΡΗΣΗ: {retention}"
        )

        nights = (
            HistoryService.get_history_nights()
        )

        if not nights:

            empty_label = Label(
                text=(
                    "ΔΕΝ ΥΠΑΡΧΟΥΝ "
                    "ΠΡΟΗΓΟΥΜΕΝΕΣ ΒΡΑΔΙΕΣ"
                ),
                size_hint_y=None,
                height=60
            )

            self.nights_layout.add_widget(
                empty_label
            )

            return

        for night in nights:

            try:
                date_object = datetime.strptime(
                    night.date,
                    "%d/%m/%Y"
                )

                weekday_names = {
                    0: "ΔΕΥΤΕΡΑ",
                    1: "ΤΡΙΤΗ",
                    2: "ΤΕΤΑΡΤΗ",
                    3: "ΠΕΜΠΤΗ",
                    4: "ΠΑΡΑΣΚΕΥΗ",
                    5: "ΣΑΒΒΑΤΟ",
                    6: "ΚΥΡΙΑΚΗ"
                }

                weekday = weekday_names[
                    date_object.weekday()
                ]

            except ValueError:
                weekday = ""

            reservation_count = (
                night.reservation_count
            )

            total_people = (
                night.total_people
            )

            total_checked = (
                night.total_checked
            )

            night_button = Button(
                text=(
                    f"{weekday} {night.date}\n"
                    f"{reservation_count} ΚΡΑΤΗΣΕΙΣ"
                    f" • {total_people} ΑΤΟΜΑ"
                    f" • CHECK {total_checked}"
                ),
                size_hint_y=None,
                height=75,
                font_size=15
            )

            night_button.bind(
                on_press=lambda instance,
                selected_night=night:
                self.open_history_night(
                    selected_night
                )
            )

            self.nights_layout.add_widget(
                night_button
            )

    def open_history_night(
        self,
        night
    ):

        self.manager.history_night = night

        reservations_screen = (
            self.manager.get_screen(
                "reservations"
            )
        )

        reservations_screen.return_screen = (
            "history"
        )

        reservations_screen.mode = "history"

        self.manager.current = "reservations"

    def open_settings(self, instance):

        if self.is_loading_retention or self.is_saving_retention:
            return

        layout = BoxLayout(
            orientation="vertical",
            padding=20,
            spacing=15
        )

        info_label = Label(
            text="ΔΙΑΤΗΡΗΣΗ ΙΣΤΟΡΙΚΟΥ",
            font_size=18,
            size_hint_y=None,
            height=45
        )

        retention_spinner = Spinner(
            text=HistoryService.get_retention_option(),
            values=(
                "72 ΩΡΕΣ",
                "1 ΕΒΔΟΜΑΔΑ",
                "15 ΗΜΕΡΕΣ",
                "1 ΜΗΝΑΣ"
            ),
            size_hint_y=None,
            height=55
        )

        save_button = Button(
            text="ΑΠΟΘΗΚΕΥΣΗ",
            size_hint_y=None,
            height=55
        )

        cancel_button = Button(
            text="ΑΚΥΡΩΣΗ",
            size_hint_y=None,
            height=55
        )

        layout.add_widget(info_label)
        layout.add_widget(retention_spinner)
        layout.add_widget(save_button)
        layout.add_widget(cancel_button)

        popup = Popup(
            title="ΡΥΘΜΙΣΕΙΣ ΙΣΤΟΡΙΚΟΥ",
            content=layout,
            size_hint=(0.85, 0.55),
            auto_dismiss=False
        )

        cancel_button.bind(
            on_press=popup.dismiss
        )

        save_button.bind(
            on_press=lambda button:
            self.save_retention(
                retention_spinner.text,
                popup,
                save_button
            )
        )

        popup.open()

    
    def save_retention(self, option, popup, save_button):

        if self.is_saving_retention:
            return

        if option not in HistoryService.RETENTION_OPTIONS:
            return

        api = getattr(self.manager, "api_client", None)

        if api is None:
            self.show_retention_error(
                popup,
                "ΑΠΑΙΤΕΙΤΑΙ ΣΥΝΔΕΣΗ"
            )
            return

        self.is_saving_retention = True

        # Κλειδώνουμε προσωρινά το κουμπί.
        save_button.disabled = True

        Thread(
            target=self._save_retention_worker,
            args=(api, option, popup, save_button),
            daemon=True
        ).start()

    def _save_retention_worker(
        self,
        api,
        option,
        popup,
        save_button
    ):

        try:
            HistoryService.set_retention_from_api(
                api_client=api,
                option=option
            )

        except Exception as error:

            if isinstance(error, APIError):
                message = str(error)

                if error.status_code == 401:
                    message = "Η ΣΥΝΔΕΣΗ ΕΧΕΙ ΛΗΞΕΙ"
                elif error.status_code == 403:
                    message = "ΜΟΝΟ Ο ADMIN ΜΠΟΡΕΙ ΝΑ ΑΛΛΑΞΕΙ ΤΙΣ ΡΥΘΜΙΣΕΙΣ"
                elif error.status_code == 0:
                    message = (
                        "ΑΒΕΒΑΙΟ ΑΠΟΤΕΛΕΣΜΑ. "
                        "ΕΛΕΓΞΕ ΤΗ ΡΥΘΜΙΣΗ ΠΡΙΝ ΞΑΝΑΔΟΚΙΜΑΣΕΙΣ"
                    )
            else:
                message = str(error)

            Clock.schedule_once(
                lambda dt, msg=message:
                self._retention_save_failed(
                    popup,
                    save_button,
                    msg
                ),
                0
            )
            return

        Clock.schedule_once(
            lambda dt: self._retention_save_success(
                popup,
                save_button
            ),
            0
        )

    def _retention_save_success(
        self,
        popup,
        save_button
    ):
        self.is_saving_retention = False
        self.is_loading_retention = False
        save_button.disabled = False

        popup.dismiss()
        self.refresh_history()

    def _retention_save_failed(
        self,
        popup,
        save_button,
        message
    ):
        self.is_saving_retention = False
        save_button.disabled = False

        self.show_retention_error(popup, message)

    def show_retention_error(self, popup, message):
        print("RETENTION SETTINGS ERROR:", message)

        # Εμφάνιση σφάλματος μέσα στο popup.
        popup.title = f"ΣΦΑΛΜΑ: {message}"


    def go_back(self, instance):
        self.manager.current = "admin"