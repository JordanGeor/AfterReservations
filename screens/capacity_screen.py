from threading import Thread
from kivy.clock import Clock
from services.api_client import APIError

from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.spinner import Spinner

from services.capacity_service import CapacityService


class CapacityScreen(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.is_saving = False
        self.is_loading = False

        main_layout = BoxLayout(
            orientation="vertical",
            padding=25,
            spacing=10
        )

        title = Label(
            text="ΧΩΡΗΤΙΚΟΤΗΤΑ & ΟΡΙΑ",
            font_size=26,
            size_hint_y=None,
            height=60
        )

        subtitle = Label(
            text="ΓΕΝΙΚΕΣ ΡΥΘΜΙΣΕΙΣ ΜΑΓΑΖΙΟΥ",
            font_size=16,
            size_hint_y=None,
            height=40
        )

        total_label = Label(
            text="ΣΥΝΟΛΙΚΗ ΧΩΡΗΤΙΚΟΤΗΤΑ",
            size_hint_y=None,
            height=30
        )

        self.total_input = TextInput(
            multiline=False,
            input_filter="int",
            size_hint_y=None,
            height=50
        )

        total_help = Label(
            text="0 = ΧΩΡΙΣ ΣΥΝΟΛΙΚΟ ΟΡΙΟ",
            font_size=13,
            size_hint_y=None,
            height=25
        )

        warning_label = Label(
            text="ΠΡΟΕΙΔΟΠΟΙΗΣΗ ΠΛΗΡΟΤΗΤΑΣ (%)",
            size_hint_y=None,
            height=30
        )

        self.warning_input = TextInput(
            multiline=False,
            input_filter="int",
            size_hint_y=None,
            height=50
        )

        warning_help = Label(
            text="Π.Χ. 90 = ΠΡΟΕΙΔΟΠΟΙΗΣΗ ΣΤΟ 90%",
            font_size=13,
            size_hint_y=None,
            height=25
        )

        hard_limit_label = Label(
            text="ΜΠΛΟΚΑΡΙΣΜΑ ΥΠΕΡΒΑΣΗΣ",
            size_hint_y=None,
            height=30
        )

        self.hard_limit_spinner = Spinner(
            text="ΟΧΙ",
            values=("ΟΧΙ", "ΝΑΙ"),
            size_hint_y=None,
            height=50
        )

        hard_limit_help = Label(
            text=(
                "ΝΑΙ = ΔΕΝ ΕΠΙΤΡΕΠΕΤΑΙ ΚΡΑΤΗΣΗ "
                "ΠΑΝΩ ΑΠΟ ΤΟ ΟΡΙΟ"
            ),
            font_size=12,
            size_hint_y=None,
            height=30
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

        self.save_button.bind(
            on_press=self.save_capacity
        )

        back_button = Button(
            text="ΠΙΣΩ",
            size_hint_y=None,
            height=55
        )

        back_button.bind(
            on_press=self.go_back
        )

        main_layout.add_widget(title)
        main_layout.add_widget(subtitle)

        main_layout.add_widget(total_label)
        main_layout.add_widget(self.total_input)
        main_layout.add_widget(total_help)

        main_layout.add_widget(warning_label)
        main_layout.add_widget(self.warning_input)
        main_layout.add_widget(warning_help)

        main_layout.add_widget(hard_limit_label)
        main_layout.add_widget(
            self.hard_limit_spinner
        )
        main_layout.add_widget(hard_limit_help)

        main_layout.add_widget(
            self.message_label
        )

        main_layout.add_widget(self.save_button)
        main_layout.add_widget(back_button)

        self.add_widget(main_layout)

    def on_pre_enter(self, *args):
        self.load_capacity()

    
    def load_capacity(self):
        if self.is_loading or self.is_saving:
            return

        self.is_loading = True
        self.update_save_button()
        self.message_label.text = "ΦΟΡΤΩΣΗ ΡΥΘΜΙΣΕΩΝ..."

        api = getattr(self.manager, "api_client", None)

        if api is None:
            self.is_loading = False
            self.update_save_button()
            self.message_label.text = "ΑΠΑΙΤΕΙΤΑΙ ΣΥΝΔΕΣΗ"
            return

        def worker():
            try:
                settings = api.get_settings()

                Clock.schedule_once(
                    lambda dt: self.show_capacity(settings)
                )

            except (APIError, Exception) as error:
                message = str(error)

                Clock.schedule_once(
                    lambda dt: self.show_error(message)
                )

        Thread(target=worker, daemon=True).start()

    def show_capacity(self, settings):
        self.is_loading = False
        self.update_save_button()

        CapacityService.total_capacity = settings["total_capacity"]
        CapacityService.warning_percentage = settings["warning_percentage"]
        CapacityService.hard_limit = settings["hard_limit"]

        self.total_input.text = str(settings["total_capacity"])
        self.warning_input.text = str(settings["warning_percentage"])

        self.hard_limit_spinner.text = (
            "ΝΑΙ" if settings["hard_limit"] else "ΟΧΙ"
        )

        self.message_label.text = ""

    def show_error(self, message):
        self.is_saving = False
        self.is_loading = False
        self.update_save_button()
        self.message_label.text = f"ΣΦΑΛΜΑ: {message}"


    
    
    def save_capacity(self, instance):
        if self.is_saving or self.is_loading:
            return

        try:
            total_capacity = int(self.total_input.text or 0)
            warning_percentage = int(self.warning_input.text)

        except ValueError:
            self.message_label.text = "ΕΛΕΓΞΕ ΤΙΣ ΤΙΜΕΣ"
            return

        if total_capacity < 0:
            self.message_label.text = (
                "Η ΧΩΡΗΤΙΚΟΤΗΤΑ ΔΕΝ ΜΠΟΡΕΙ ΝΑ ΕΙΝΑΙ ΑΡΝΗΤΙΚΗ"
            )
            return

        if not 1 <= warning_percentage <= 100:
            self.message_label.text = (
                "Η ΠΡΟΕΙΔΟΠΟΙΗΣΗ ΠΡΕΠΕΙ ΝΑ ΕΙΝΑΙ 1-100%"
            )
            return

        api = getattr(self.manager, "api_client", None)

        if api is None:
            self.message_label.text = "ΑΠΑΙΤΕΙΤΑΙ ΣΥΝΔΕΣΗ"
            return

        hard_limit = self.hard_limit_spinner.text == "ΝΑΙ"

        self.is_saving = True
        self.update_save_button()
        self.message_label.text = "ΑΠΟΘΗΚΕΥΣΗ..."

        def worker():
            try:
                settings = CapacityService.update_settings_from_api(
                    api_client=api,
                    total_capacity=total_capacity,
                    warning_percentage=warning_percentage,
                    hard_limit=hard_limit
                )

                Clock.schedule_once(
                    lambda dt, saved=settings:
                    self.save_success(saved),
                    0
                )

            except Exception as error:
                message = str(error)

                Clock.schedule_once(
                    lambda dt, msg=message:
                    self.show_error(msg),
                    0
                )

        Thread(target=worker, daemon=True).start()


        def worker():
            try:
                settings = CapacityService.update_settings_from_api(
                    api_client=api,
                    total_capacity=total_capacity,
                    warning_percentage=warning_percentage,
                    hard_limit=hard_limit
                )

                Clock.schedule_once(
                    lambda dt: self.save_success(settings)
                )

            except Exception as error:
                message = str(error)

                Clock.schedule_once(
                    lambda dt: self.show_error(message)
                )

        Thread(target=worker, daemon=True).start()

    def save_success(self, settings):
        self.is_saving = False
        self.update_save_button()
        self.show_capacity(settings)
        self.message_label.text = "ΟΙ ΡΥΘΜΙΣΕΙΣ ΑΠΟΘΗΚΕΥΤΗΚΑΝ"

    def update_save_button(self):
        self.save_button.disabled = (
            self.is_saving or self.is_loading
        )

    def go_back(self, instance):
        self.manager.current = "admin"