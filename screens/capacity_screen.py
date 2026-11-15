from threading import Thread
from kivy.clock import Clock
from services.api_client import APIError

from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.spinner import Spinner, SpinnerOption
from kivy.uix.scrollview import ScrollView
from kivy.graphics import Color, Rectangle, RoundedRectangle
from kivy.metrics import dp

from services.capacity_service import CapacityService


class RoundedSpinnerOption(SpinnerOption):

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
            pos=self._update_rounded_bg,
            size=self._update_rounded_bg
        )

    def _update_rounded_bg(self, *args):
        self.rounded_bg.pos = self.pos
        self.rounded_bg.size = self.size


class CapacityScreen(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.is_saving = False
        self.is_loading = False

        with self.canvas.before:
            Color(0.035, 0.035, 0.035, 1)
            self.bg_rect = Rectangle(pos=self.pos, size=self.size)

        self.bind(
            pos=self._update_background,
            size=self._update_background
        )

        scroll = ScrollView(
            do_scroll_x=False,
            bar_width=dp(4)
        )

        main_layout = BoxLayout(
            orientation="vertical",
            padding=[dp(16), dp(22), dp(16), dp(24)],
            spacing=dp(14),
            size_hint_y=None
        )

        main_layout.bind(
            minimum_height=main_layout.setter("height")
        )

        title = Label(
            text="ΧΩΡΗΤΙΚΟΤΗΤΑ & ΟΡΙΑ",
            font_size=28,
            bold=True,
            color=(1, 1, 1, 1),
            size_hint_y=None,
            height=60
        )

        subtitle = Label(
            text="ΓΕΝΙΚΕΣ ΡΥΘΜΙΣΕΙΣ ΜΑΓΑΖΙΟΥ",
            font_size=15,
            color=(0.62, 0.70, 0.82, 1),
            size_hint_y=None,
            height=40
        )

        total_label = Label(
            color=(0.9, 0.94, 1, 1),
            text="ΣΥΝΟΛΙΚΗ ΧΩΡΗΤΙΚΟΤΗΤΑ",
            size_hint_y=None,
            height=30
        )

        self.total_input = TextInput(
            multiline=False,
            input_filter="int",
            size_hint_y=None,
            height=50,
            background_normal="",
            background_active="",
            background_color=(0.12, 0.16, 0.23, 1),
            foreground_color=(1, 1, 1, 1),
            cursor_color=(0.3, 0.65, 1, 1),
            padding=[14, 12]
        )

        total_help = Label(
            color=(0.62, 0.70, 0.82, 1),
            text="0 = ΧΩΡΙΣ ΣΥΝΟΛΙΚΟ ΟΡΙΟ",
            font_size=13,
            size_hint_y=None,
            height=25
        )

        warning_label = Label(
            color=(0.9, 0.94, 1, 1),
            text="ΠΡΟΕΙΔΟΠΟΙΗΣΗ ΠΛΗΡΟΤΗΤΑΣ (%)",
            size_hint_y=None,
            height=30
        )

        self.warning_input = TextInput(
            multiline=False,
            input_filter="int",
            size_hint_y=None,
            height=50,
            background_normal="",
            background_active="",
            background_color=(0.12, 0.16, 0.23, 1),
            foreground_color=(1, 1, 1, 1),
            cursor_color=(0.3, 0.65, 1, 1),
            padding=[14, 12]
        )

        warning_help = Label(
            color=(0.62, 0.70, 0.82, 1),
            text="Π.Χ. 90 = ΠΡΟΕΙΔΟΠΟΙΗΣΗ ΣΤΟ 90%",
            font_size=13,
            size_hint_y=None,
            height=25
        )

        hard_limit_label = Label(
            color=(0.9, 0.94, 1, 1),
            text="ΜΠΛΟΚΑΡΙΣΜΑ ΥΠΕΡΒΑΣΗΣ",
            size_hint_y=None,
            height=30
        )

        self.hard_limit_spinner = Spinner(
            text="ΟΧΙ",
            values=("ΟΧΙ", "ΝΑΙ"),
            size_hint_y=None,
            height=dp(50),
            background_normal="",
            background_down="",
            background_color=(0, 0, 0, 0),
            color=(1, 1, 1, 1),
            bold=True,
            option_cls=RoundedSpinnerOption
        )

        with self.hard_limit_spinner.canvas.before:
            Color(0.17, 0.17, 0.19, 1)
            spinner_background = RoundedRectangle(
                pos=self.hard_limit_spinner.pos,
                size=self.hard_limit_spinner.size,
                radius=[dp(12)]
            )

        self.hard_limit_spinner.bind(
            pos=lambda instance, value:
                setattr(spinner_background, "pos", value),
            size=lambda instance, value:
                setattr(spinner_background, "size", value)
        )

        hard_limit_help = Label(
            color=(0.62, 0.70, 0.82, 1),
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
            color=(0.65, 0.82, 1, 1),
            font_size=14,
            size_hint_y=None,
            height=40
        )

        self.save_button = Button(
            text="ΑΠΟΘΗΚΕΥΣΗ",
            size_hint_y=None,
            height=55,
            bold=True,
            font_size=17,
            background_normal="",
            background_color=(0, 0, 0, 0),
            color=(1, 1, 1, 1)
        )

        self.save_button.bind(
            on_press=self.save_capacity
        )

        back_button = Button(
            text="ΠΙΣΩ",
            size_hint_y=None,
            height=55,
            bold=True,
            font_size=16,
            background_normal="",
            background_color=(0, 0, 0, 0),
            color=(1, 1, 1, 1)
        )

        back_button.bind(
            on_press=self.go_back
        )
        for button, color in (
            (self.save_button, (0.17, 0.17, 0.19, 1)),
            (back_button, (0.17, 0.17, 0.19, 1))
        ):
            with button.canvas.before:
                Color(*color)
                background = RoundedRectangle(
                    pos=button.pos,
                    size=button.size,
                    radius=[dp(12)]
                )

            button.bind(
                pos=lambda instance, value, rect=background:
                    setattr(rect, "pos", value),
                size=lambda instance, value, rect=background:
                    setattr(rect, "size", value)
            )


        for field in (self.total_input, self.warning_input):
            field.input_type = "text"
            field.input_filter = "int"
            field.readonly = False
            field.disabled = False
            field.background_normal = ""
            field.background_active = ""
            field.background_color = (0.17, 0.17, 0.19, 1)
            field.foreground_color = (1, 1, 1, 1)
            field.cursor_color = (1, 1, 1, 1)
            field.selection_color = (0.4, 0.4, 0.4, 0.5)
            field.font_size = dp(18)
            field.padding = [dp(14), dp(6), dp(14), dp(6)]
            field.valign = "center"

        self.total_input.bind(
            focus=lambda field, focused:
                print(
                    "CAPACITY DEBUG TOTAL:",
                    "focus=", focused,
                    "disabled=", field.disabled,
                    "readonly=", field.readonly,
                    "input_type=", field.input_type
                )
        )

        self.warning_input.bind(
            focus=lambda field, focused:
                print(
                    "CAPACITY DEBUG WARNING:",
                    "focus=", focused,
                    "disabled=", field.disabled,
                    "readonly=", field.readonly,
                    "input_type=", field.input_type
                )
        )

        self.total_input.bind(
            text=lambda field, value:
                print("CAPACITY TEXT TOTAL:", repr(value))
        )

        self.warning_input.bind(
            text=lambda field, value:
                print("CAPACITY TEXT WARNING:", repr(value))
        )

        main_layout.add_widget(title)
        main_layout.add_widget(subtitle)

        total_card = self.make_card(dp(150))
        total_card.add_widget(total_label)
        total_card.add_widget(self.total_input)
        total_card.add_widget(total_help)
        main_layout.add_widget(total_card)

        warning_card = self.make_card(dp(150))
        warning_card.add_widget(warning_label)
        warning_card.add_widget(self.warning_input)
        warning_card.add_widget(warning_help)
        main_layout.add_widget(warning_card)

        hard_limit_card = self.make_card(dp(160))
        hard_limit_card.add_widget(hard_limit_label)
        hard_limit_card.add_widget(self.hard_limit_spinner)
        hard_limit_card.add_widget(hard_limit_help)
        main_layout.add_widget(hard_limit_card)

        main_layout.add_widget(self.message_label)
        main_layout.add_widget(self.save_button)
        main_layout.add_widget(back_button)

        scroll.add_widget(main_layout)
        self.add_widget(scroll)

    def make_card(self, height):
        card = BoxLayout(
            orientation="vertical",
            padding=dp(12),
            spacing=dp(6),
            size_hint_y=None,
            height=height
        )

        with card.canvas.before:
            Color(0.14, 0.14, 0.16, 1)
            rectangle = RoundedRectangle(
                pos=card.pos,
                size=card.size,
                radius=[dp(12)]
            )

        card.bind(
            pos=lambda instance, value:
                setattr(rectangle, "pos", value),
            size=lambda instance, value:
                setattr(rectangle, "size", value)
        )

        return card

    def _update_background(self, *args):
        self.bg_rect.pos = self.pos
        self.bg_rect.size = self.size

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