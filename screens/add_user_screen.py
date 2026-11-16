from threading import Thread
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.graphics import Color, Rectangle, RoundedRectangle
from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from widgets.hover_button import HoverButton as Button
from widgets.hover_spinner import HoverSpinner as Spinner
from widgets.dark_spinner_option import DarkSpinnerOption
from kivy.uix.textinput import TextInput

from widgets.uppercase_input import UppercaseTextInput


class AddUserScreen(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        with self.canvas.before:
            Color(0.035, 0.035, 0.035, 1)
            self.background_shape = Rectangle(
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
            text="ΝΕΟΣ ΧΡΗΣΤΗΣ",
            font_size=dp(27),
            bold=True,
            color=(1, 1, 1, 1),
            size_hint_y=None,
            height=dp(65)
        )
        layout.add_widget(title)

        self.name_input = UppercaseTextInput(
            hint_text="ΟΝΟΜΑ",
            multiline=False,
            font_size=dp(17),
            foreground_color=(1, 1, 1, 1),
            hint_text_color=(0.6, 0.6, 0.6, 1),
            background_normal="",
            background_active="",
            background_color=(0, 0, 0, 0),
            padding=[dp(14), dp(15), dp(14), dp(10)]
        )

        name_container = self._input_container(
            self.name_input
        )
        layout.add_widget(name_container)

        self.pin_input = TextInput(
            hint_text="PIN 4 ΨΗΦΙΩΝ",
            multiline=False,
            input_filter="int",
            input_type="number",
            password=True,
            font_size=dp(17),
            foreground_color=(1, 1, 1, 1),
            hint_text_color=(0.6, 0.6, 0.6, 1),
            background_normal="",
            background_active="",
            background_color=(0, 0, 0, 0),
            padding=[dp(14), dp(15), dp(14), dp(10)]
        )

        pin_container = self._input_container(
            self.pin_input
        )
        layout.add_widget(pin_container)

        self.role_spinner = Spinner(
            option_cls=DarkSpinnerOption,
            text="STAFF",
            values=("ADMIN", "STAFF", "RECEPTION"),
            font_size=dp(16),
            bold=True,
            color=(1, 1, 1, 1),
            size_hint_y=None,
            height=dp(56),
            background_normal="",
            background_down="",
            background_color=(0, 0, 0, 0)
        )

        self._rounded_background(
            self.role_spinner,
            (0.16, 0.16, 0.18, 1)
        )
        layout.add_widget(self.role_spinner)

        layout.add_widget(Label(size_hint_y=1))

        self.message_label = Label(
            text="",
            font_size=dp(14),
            color=(1, 0.55, 0.55, 1),
            halign="center",
            valign="middle",
            size_hint_y=None,
            height=dp(55)
        )

        self.message_label.bind(
            size=lambda widget, value:
            setattr(widget, "text_size", value)
        )
        layout.add_widget(self.message_label)

        self.save_button = self._make_button(
            "ΔΗΜΙΟΥΡΓΙΑ ΧΡΗΣΤΗ",
            (0.24, 0.24, 0.27, 1),
            dp(60)
        )
        self.save_button.bind(on_press=self.save_user)
        layout.add_widget(self.save_button)

        back_button = self._make_button(
            "ΠΙΣΩ",
            (0.17, 0.17, 0.19, 1),
            dp(55)
        )
        back_button.bind(on_press=self.go_back)
        layout.add_widget(back_button)

        self.add_widget(layout)

    def _update_background(self, *args):
        self.background_shape.pos = self.pos
        self.background_shape.size = self.size

    @staticmethod
    def _rounded_background(widget, fill):
        with widget.canvas.before:
            Color(*fill)
            shape = RoundedRectangle(
                pos=widget.pos,
                size=widget.size,
                radius=[dp(12)]
            )

        widget.bind(
            pos=lambda instance, value:
            setattr(shape, "pos", value),
            size=lambda instance, value:
            setattr(shape, "size", value)
        )

    @classmethod
    def _input_container(cls, text_input):
        container = BoxLayout(
            size_hint_y=None,
            height=dp(56)
        )
        cls._rounded_background(
            container,
            (0.16, 0.16, 0.18, 1)
        )
        container.add_widget(text_input)
        return container

    @classmethod
    def _make_button(cls, text, fill, height):
        button = Button(
            text=text,
            font_size=dp(15),
            bold=True,
            color=(1, 1, 1, 1),
            size_hint_y=None,
            height=height,
            background_normal="",
            background_down="",
            background_color=(0, 0, 0, 0)
        )
        cls._rounded_background(button, fill)
        return button

    def on_pre_enter(self, *args):
        self.name_input.text = ""
        self.pin_input.text = ""
        self.role_spinner.text = "STAFF"
        self.message_label.text = ""

    def save_user(self, instance):
        if getattr(self, "is_saving", False):
            return

        name = self.name_input.text.strip()
        pin = self.pin_input.text.strip()
        role = self.role_spinner.text.lower()

        if not name:
            self.message_label.text = "ΣΥΜΠΛΗΡΩΣΕ ΟΝΟΜΑ"
            return

        if len(pin) != 4 or not pin.isascii() or not pin.isdigit():
            self.message_label.text = "ΤΟ PIN ΠΡΕΠΕΙ ΝΑ ΕΧΕΙ 4 ΨΗΦΙΑ"
            return

        if role not in ("admin", "staff", "reception"):
            self.message_label.text = "ΜΗ ΕΓΚΥΡΟΣ ΡΟΛΟΣ"
            return

        api = getattr(self.manager, "api_client", None)
        if api is None:
            self.message_label.text = "ΑΠΑΙΤΕΙΤΑΙ ΣΥΝΔΕΣΗ"
            return

        self.is_saving = True
        self.save_button.disabled = True
        self.message_label.text = "ΑΠΟΘΗΚΕΥΣΗ..."

        def worker():
            try:
                api.create_user(name, pin, role)
            except Exception as error:
                message = str(error)
                Clock.schedule_once(
                    lambda dt: self._save_failed(message), 0
                )
            else:
                Clock.schedule_once(
                    lambda dt: self._save_succeeded(), 0
                )

        Thread(target=worker, daemon=True).start()

    def _save_failed(self, message):
        self.is_saving = False
        self.save_button.disabled = False
        self.message_label.text = message

    def _save_succeeded(self):
        self.is_saving = False
        self.save_button.disabled = False
        self.manager.current = "users"

    def go_back(self, instance):
        self.manager.current = "users"