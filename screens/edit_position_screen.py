from kivy.metrics import dp
from kivy.graphics import Color, Rectangle, RoundedRectangle
from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from widgets.hover_button import HoverButton as Button
from kivy.uix.textinput import TextInput

from widgets.uppercase_input import UppercaseTextInput
from threading import Thread
from kivy.clock import Clock
from services.position_service import PositionService


class EditPositionScreen(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.is_saving = False

        self.position_id = None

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

        main_layout = BoxLayout(
            orientation="vertical",
            padding=[dp(20), dp(24), dp(20), dp(20)],
            spacing=dp(12)
        )

        title = Label(
            text="ΕΠΕΞΕΡΓΑΣΙΑ ΠΟΣΤΟΥ",
            font_size=dp(25),
            bold=True,
            color=(1, 1, 1, 1),
            size_hint_y=None,
            height=dp(65)
        )
        main_layout.add_widget(title)

        name_label = Label(
            text="ΟΝΟΜΑ ΠΟΣΤΟΥ",
            font_size=dp(15),
            color=(1, 1, 1, 1),
            halign="left",
            size_hint_y=None,
            height=dp(30)
        )
        name_label.bind(
            size=lambda widget, value:
            setattr(widget, "text_size", value)
        )
        main_layout.add_widget(name_label)

        self.name_input = UppercaseTextInput(
            multiline=False,
            font_size=dp(17),
            foreground_color=(1, 1, 1, 1),
            hint_text_color=(0.6, 0.6, 0.6, 1),
            background_normal="",
            background_active="",
            background_color=(0, 0, 0, 0),
            padding=[dp(14), dp(15), dp(14), dp(10)]
        )
        main_layout.add_widget(
            self._input_container(self.name_input)
        )

        capacity_label = Label(
            text="ΟΡΙΟ ΑΤΟΜΩΝ (0 = ΧΩΡΙΣ ΟΡΙΟ)",
            font_size=dp(15),
            color=(1, 1, 1, 1),
            halign="left",
            size_hint_y=None,
            height=dp(30)
        )
        capacity_label.bind(
            size=lambda widget, value:
            setattr(widget, "text_size", value)
        )
        main_layout.add_widget(capacity_label)

        self.capacity_input = TextInput(
            multiline=False,
            input_filter="int",
            input_type="number",
            font_size=dp(17),
            foreground_color=(1, 1, 1, 1),
            background_normal="",
            background_active="",
            background_color=(0, 0, 0, 0),
            padding=[dp(14), dp(15), dp(14), dp(10)]
        )
        main_layout.add_widget(
            self._input_container(self.capacity_input)
        )

        main_layout.add_widget(Label(size_hint_y=1))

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
        main_layout.add_widget(self.message_label)

        save_button = self._make_button(
            "ΑΠΟΘΗΚΕΥΣΗ",
            (0.24, 0.24, 0.27, 1),
            dp(60)
        )
        self.save_button = save_button
        save_button.bind(on_press=self.save_position)
        main_layout.add_widget(save_button)

        back_button = self._make_button(
            "ΠΙΣΩ",
            (0.17, 0.17, 0.19, 1),
            dp(55)
        )
        back_button.bind(on_press=self.go_back)
        main_layout.add_widget(back_button)

        self.add_widget(main_layout)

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
        self.load_position()

    def load_position(self):

        self.message_label.text = ""

        position = PositionService.get_position(
            self.position_id
        )

        if position is None:
            self.message_label.text = (
                "ΤΟ ΠΟΣΤΟ ΔΕΝ ΒΡΕΘΗΚΕ"
            )
            return

        self.name_input.text = position.name
        self.capacity_input.text = str(
            position.capacity
        )

    def save_position(self, instance):
        if self.is_saving:
            return

        name = self.name_input.text.strip().upper()

        if not name:
            self.message_label.text = "ΣΥΜΠΛΗΡΩΣΕ ΟΝΟΜΑ ΠΟΣΤΟΥ"
            return

        try:
            capacity = int(self.capacity_input.text or 0)
        except ValueError:
            self.message_label.text = "ΕΛΕΓΞΕ ΤΟ ΟΡΙΟ"
            return

        if capacity < 0:
            self.message_label.text = "ΤΟ ΟΡΙΟ ΔΕΝ ΜΠΟΡΕΙ ΝΑ ΕΙΝΑΙ ΑΡΝΗΤΙΚΟ"
            return

        api = getattr(self.manager, "api_client", None)

        if api is None:
            self.message_label.text = "ΑΠΑΙΤΕΙΤΑΙ ΣΥΝΔΕΣΗ"
            return

        self.is_saving = True
        self.save_button.disabled = True
        self.message_label.text = "ΑΠΟΘΗΚΕΥΣΗ..."

        Thread(
            target=self._save_position_worker,
            args=(api, self.position_id, name, capacity),
            daemon=True
        ).start()

    def _save_position_worker(self, api, position_id, name, capacity):
        try:
            api.update_position(position_id, name, capacity)
        except Exception as error:
            message = str(error) or "ΑΠΟΤΥΧΙΑ ΑΠΟΘΗΚΕΥΣΗΣ"
            Clock.schedule_once(
                lambda dt, msg=message: self._save_position_done(False, msg),
                0
            )
            return

        Clock.schedule_once(
            lambda dt: self._save_position_done(True, ""),
            0
        )

    def _save_position_done(self, success, message):
        self.is_saving = False
        self.save_button.disabled = False

        if not success:
            self.message_label.text = message
            return

        self.manager.current = "positions"

    def go_back(self, instance):
        self.manager.current = "positions"