from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.spinner import Spinner
from kivy.uix.textinput import TextInput

from widgets.uppercase_input import UppercaseTextInput
from threading import Thread
from kivy.clock import Clock
from services.api_client import APIError


class EditUserScreen(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.user_id = None
        self.is_saving = False
        self.is_loading = False

        layout = BoxLayout(
            orientation="vertical",
            padding=30,
            spacing=15
        )

        title = Label(
            text="ΕΠΕΞΕΡΓΑΣΙΑ ΧΡΗΣΤΗ",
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
            hint_text="ΝΕΟ PIN (ΠΡΟΑΙΡΕΤΙΚΟ)",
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
            text="ΑΠΟΘΗΚΕΥΣΗ ΑΛΛΑΓΩΝ",
            size_hint_y=None,
            height=60
        )

        save_button.bind(
            on_press=self.save_changes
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


    def load_user(self, user_id):
        self.user_id = user_id
        self.name_input.text = ""
        self.pin_input.text = ""
        self.role_spinner.text = "STAFF"
        self.message_label.text = "LOADING..."
        self.is_loading = True

        api = getattr(self.manager, "api_client", None)

        if api is None:
            self.message_label.text = "API CONNECTION REQUIRED"
            self.is_loading = False
            return

        def worker():
            try:
                user = api.get_user(user_id)
                Clock.schedule_once(
                    lambda dt: self.finish_loading(user, user_id)
                )
            except (APIError, Exception) as error:
                message = str(error)
                Clock.schedule_once(
                    lambda dt: self.show_load_error(message, user_id)
                )

        Thread(target=worker, daemon=True).start()

    def finish_loading(self, user, user_id):
        if self.user_id != user_id:
            return

        self.is_loading = False

        if user is None:
            self.message_label.text = "USER NOT FOUND"
            return

        self.name_input.text = user.get("name", "")
        self.role_spinner.text = user.get("role", "staff").upper()
        self.pin_input.text = ""
        self.message_label.text = ""

    def show_load_error(self, message, user_id):
        if self.user_id != user_id:
            return

        self.is_loading = False
        self.message_label.text = message

    def save_changes(self, instance):
        if self.user_id is None or self.is_saving or self.is_loading:
            return

        name = self.name_input.text.strip().upper()
        pin = self.pin_input.text
        role = self.role_spinner.text.lower()

        if not name:
            self.message_label.text = "NAME IS REQUIRED"
            return

        if pin and (
            len(pin) != 4
            or not pin.isascii()
            or not pin.isdigit()
        ):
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
        self.message_label.text = "SAVING..."
        user_id = self.user_id

        def worker():
            try:
                api.update_user(user_id, name, pin, role)
                Clock.schedule_once(
                    lambda dt: self.finish_saving(user_id)
                )
            except Exception as error:
                message = str(error)
                Clock.schedule_once(
                    lambda dt: self.show_save_error(message, user_id)
                )

        Thread(target=worker, daemon=True).start()

    def finish_saving(self, user_id):
        if self.user_id != user_id:
            return

        self.is_saving = False
        self.manager.current = "users"

    def show_save_error(self, message, user_id):
        if self.user_id != user_id:
            return

        self.is_saving = False
        self.message_label.text = message

    def go_back(self, instance):
        if self.is_saving:
            return

        self.user_id = None
        self.manager.current = "users"
