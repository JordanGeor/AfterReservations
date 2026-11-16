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
from threading import Thread
from kivy.clock import Clock
from services.api_client import APIError


class EditUserScreen(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.user_id = None
        self.is_saving = False
        self.is_loading = False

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
            text="ΕΠΕΞΕΡΓΑΣΙΑ ΧΡΗΣΤΗ",
            font_size=dp(25),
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
        layout.add_widget(
            self._input_container(self.name_input)
        )

        self.pin_input = TextInput(
            hint_text="ΝΕΟ PIN (ΠΡΟΑΙΡΕΤΙΚΟ)",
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
        layout.add_widget(
            self._input_container(self.pin_input)
        )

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
            "ΑΠΟΘΗΚΕΥΣΗ ΑΛΛΑΓΩΝ",
            (0.24, 0.24, 0.27, 1),
            dp(60)
        )
        self.save_button.bind(on_press=self.save_changes)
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

    def load_user(self, user_id):
        self.user_id = user_id
        self.name_input.text = ""
        self.pin_input.text = ""
        self.role_spinner.text = "STAFF"
        self.message_label.text = "ΦΟΡΤΩΣΗ ΧΡΗΣΤΗ..."
        self.is_loading = True

        api = getattr(self.manager, "api_client", None)

        if api is None:
            self.message_label.text = "ΑΠΑΙΤΕΙΤΑΙ ΣΥΝΔΕΣΗ"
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
            self.message_label.text = "Ο ΧΡΗΣΤΗΣ ΔΕΝ ΒΡΕΘΗΚΕ"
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
            self.message_label.text = "ΣΥΜΠΛΗΡΩΣΕ ΟΝΟΜΑ"
            return

        if pin and (
            len(pin) != 4
            or not pin.isascii()
            or not pin.isdigit()
        ):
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
        self.message_label.text = "ΑΠΟΘΗΚΕΥΣΗ..."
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
