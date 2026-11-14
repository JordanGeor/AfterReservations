from threading import Thread
from kivy.clock import Clock
from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.spinner import Spinner
from kivy.uix.textinput import TextInput

from widgets.uppercase_input import UppercaseTextInput


class AddUserScreen(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        layout = BoxLayout(
            orientation="vertical",
            padding=30,
            spacing=15
        )

        title = Label(
            text="ΝΕΟΣ ΧΡΗΣΤΗΣ",
            font_size=28,
            size_hint_y=None,
            height=70
        )

        self.name_input = UppercaseTextInput(
            hint_text="ΟΝΟΜΑ",
            multiline=False,
            size_hint_y=None,
            height=55
        )

        self.pin_input = TextInput(
            hint_text="PIN 4 ΨΗΦΙΩΝ",
            multiline=False,
            input_filter="int",
            password=True,
            size_hint_y=None,
            height=55
        )

        self.role_spinner = Spinner(
            text="STAFF",
            values=(
                "ADMIN",
                "STAFF",
                "RECEPTION"
            ),
            size_hint_y=None,
            height=55
        )

        save_button = Button(
            text="ΔΗΜΙΟΥΡΓΙΑ ΧΡΗΣΤΗ",
            size_hint_y=None,
            height=60
        )

        self.save_button = save_button

        save_button.bind(
            on_press=self.save_user
        )

        self.message_label = Label(
            text="",
            size_hint_y=None,
            height=50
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
        layout.add_widget(self.name_input)
        layout.add_widget(self.pin_input)
        layout.add_widget(self.role_spinner)
        layout.add_widget(save_button)
        layout.add_widget(self.message_label)
        layout.add_widget(back_button)

        self.add_widget(layout)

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
            self.message_label.text = "ENTER NAME"
            return

        if len(pin) != 4 or not pin.isascii() or not pin.isdigit():
            self.message_label.text = "PIN MUST HAVE 4 DIGITS"
            return

        if role not in ("admin", "staff", "reception"):
            self.message_label.text = "INVALID ROLE"
            return

        api = getattr(self.manager, "api_client", None)
        if api is None:
            self.message_label.text = "API CONNECTION REQUIRED"
            return

        self.is_saving = True
        self.save_button.disabled = True
        self.message_label.text = "SAVING..."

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