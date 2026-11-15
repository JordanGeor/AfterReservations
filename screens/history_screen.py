from datetime import datetime
from threading import Thread
from kivy.clock import Clock
from services.api_client import APIError

from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.image import Image

from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup
from kivy.uix.spinner import Spinner, SpinnerOption
from kivy.graphics import Color, Rectangle, RoundedRectangle
from kivy.metrics import dp


from services.history_service import HistoryService


class RoundedHistoryOption(SpinnerOption):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.background_normal = ""
        self.background_down = ""
        self.background_color = (0, 0, 0, 0)
        self.color = (1, 1, 1, 1)

        with self.canvas.before:
            Color(0.17, 0.17, 0.19, 1)
            self.rounded_bg = RoundedRectangle(
                pos=self.pos,
                size=self.size,
                radius=[dp(12)]
            )

        self.bind(
            pos=self._update_bg,
            size=self._update_bg
        )

    def _update_bg(self, *args):
        self.rounded_bg.pos = self.pos
        self.rounded_bg.size = self.size


class HistoryScreen(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        with self.canvas.before:
            Color(0.035, 0.035, 0.035, 1)
            self.bg_rect = Rectangle(pos=self.pos, size=self.size)

        self.bind(
            pos=self._update_background,
            size=self._update_background
        )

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
            text="",
            size_hint_x=None,
            width=dp(60),
            background_normal="",
            background_color=(0, 0, 0, 0),
            color=(1, 1, 1, 1),
            bold=True
        )

        self.settings_button.bind(
            on_press=self.open_settings
        )

        settings_icon = Image(
            source="assets/icons/settings.png",
            size_hint=(None, None),
            size=(dp(26), dp(26)),
            pos_hint={"center_x": 0.5, "center_y": 0.5}
        )

        self.settings_button.add_widget(settings_icon)

        def update_settings_icon(*args):
            settings_icon.center = self.settings_button.center

        self.settings_button.bind(
            pos=update_settings_icon,
            size=update_settings_icon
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
            height=55,
            background_normal="",
            background_color=(0, 0, 0, 0),
            color=(1, 1, 1, 1),
            bold=True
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

        for button in (self.settings_button, back_button):
            with button.canvas.before:
                Color(0.17, 0.17, 0.19, 1)
                rect = RoundedRectangle(
                    pos=button.pos,
                    size=button.size,
                    radius=[dp(12)]
                )

            button.bind(
                pos=lambda instance, value, r=rect:
                    setattr(r, "pos", value),
                size=lambda instance, value, r=rect:
                    setattr(r, "size", value)
            )

        self.add_widget(main_layout)

    
    def _update_background(self, *args):
        self.bg_rect.pos = self.pos
        self.bg_rect.size = self.size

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
                height=dp(85),
                font_size=15,
                bold=True,
                color=(1, 1, 1, 1),
                background_normal="",
                background_color=(0, 0, 0, 0)
            )

            with night_button.canvas.before:
                Color(0.14, 0.14, 0.16, 1)
                night_bg = RoundedRectangle(
                    pos=night_button.pos,
                    size=night_button.size,
                    radius=[dp(12)]
                )

            night_button.bind(
                pos=lambda instance, value, r=night_bg:
                    setattr(r, "pos", value),
                size=lambda instance, value, r=night_bg:
                    setattr(r, "size", value)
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
            padding=dp(20),
            spacing=dp(15)
        )

        with layout.canvas.before:
            Color(0.10, 0.10, 0.12, 1)
            layout_bg = RoundedRectangle(
                pos=layout.pos,
                size=layout.size,
                radius=[dp(12)]
            )

        layout.bind(
            pos=lambda instance, value:
                setattr(layout_bg, "pos", value),
            size=lambda instance, value:
                setattr(layout_bg, "size", value)
        )

        info_label = Label(
            text="ΔΙΑΤΗΡΗΣΗ ΙΣΤΟΡΙΚΟΥ",
            font_size=18,
            bold=True,
            color=(1, 1, 1, 1),
            size_hint_y=None,
            height=dp(45)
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
            height=dp(55),
            background_normal="",
            background_down="",
            background_color=(0.17, 0.17, 0.19, 1),
            color=(1, 1, 1, 1),
            bold=True,
            option_cls=RoundedHistoryOption
        )

        retention_spinner.background_color = (0, 0, 0, 0)

        with retention_spinner.canvas.before:
            Color(0.17, 0.17, 0.19, 1)
            spinner_bg = RoundedRectangle(
                pos=retention_spinner.pos,
                size=retention_spinner.size,
                radius=[dp(12)]
            )

        retention_spinner.bind(
            pos=lambda instance, value:
                setattr(spinner_bg, "pos", value),
            size=lambda instance, value:
                setattr(spinner_bg, "size", value)
        )

        save_button = Button(
            text="ΑΠΟΘΗΚΕΥΣΗ",
            size_hint_y=None,
            height=dp(55),
            bold=True,
            color=(1, 1, 1, 1),
            background_normal="",
            background_color=(0, 0, 0, 0)
        )

        cancel_button = Button(
            text="ΑΚΥΡΩΣΗ",
            size_hint_y=None,
            height=dp(55),
            bold=True,
            color=(1, 1, 1, 1),
            background_normal="",
            background_color=(0, 0, 0, 0)
        )

        for button in (save_button, cancel_button):
            with button.canvas.before:
                Color(0.17, 0.17, 0.19, 1)
                button_bg = RoundedRectangle(
                    pos=button.pos,
                    size=button.size,
                    radius=[dp(12)]
                )

            button.bind(
                pos=lambda instance, value, r=button_bg:
                    setattr(r, "pos", value),
                size=lambda instance, value, r=button_bg:
                    setattr(r, "size", value)
            )

        layout.add_widget(info_label)
        layout.add_widget(retention_spinner)
        layout.add_widget(save_button)
        layout.add_widget(cancel_button)

        popup = Popup(
            title="ΡΥΘΜΙΣΕΙΣ ΙΣΤΟΡΙΚΟΥ",
            content=layout,
            size_hint=(0.85, 0.65),
            auto_dismiss=False,
            background="",
            background_color=(0, 0, 0, 0),
            title_color=(1, 1, 1, 1)
        )

        with popup.canvas.before:
            Color(0.10, 0.10, 0.12, 1)
            popup_bg = RoundedRectangle(
                pos=popup.pos,
                size=popup.size,
                radius=[dp(16)]
            )

        popup.bind(
            pos=lambda instance, value:
                setattr(popup_bg, "pos", value),
            size=lambda instance, value:
                setattr(popup_bg, "size", value)
        )

        cancel_button.bind(on_press=popup.dismiss)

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