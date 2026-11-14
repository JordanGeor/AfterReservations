from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput

from widgets.uppercase_input import UppercaseTextInput
from services.position_service import PositionService


class EditPositionScreen(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.position_id = None

        main_layout = BoxLayout(
            orientation="vertical",
            padding=25,
            spacing=10
        )

        title = Label(
            text="ΕΠΕΞΕΡΓΑΣΙΑ ΠΟΣΤΟΥ",
            font_size=26,
            size_hint_y=None,
            height=60
        )

        name_label = Label(
            text="ΟΝΟΜΑ ΠΟΣΤΟΥ",
            size_hint_y=None,
            height=30
        )

        self.name_input = UppercaseTextInput(
            multiline=False,
            size_hint_y=None,
            height=50
        )

        capacity_label = Label(
            text="ΟΡΙΟ ΑΤΟΜΩΝ (0 = ΧΩΡΙΣ ΟΡΙΟ)",
            size_hint_y=None,
            height=30
        )

        self.capacity_input = TextInput(
            multiline=False,
            input_filter="int",
            size_hint_y=None,
            height=50
        )

        self.message_label = Label(
            text="",
            size_hint_y=None,
            height=40
        )

        save_button = Button(
            text="ΑΠΟΘΗΚΕΥΣΗ",
            size_hint_y=None,
            height=60
        )

        save_button.bind(
            on_press=self.save_position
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
        main_layout.add_widget(name_label)
        main_layout.add_widget(self.name_input)
        main_layout.add_widget(capacity_label)
        main_layout.add_widget(self.capacity_input)
        main_layout.add_widget(self.message_label)
        main_layout.add_widget(save_button)
        main_layout.add_widget(back_button)

        self.add_widget(main_layout)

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

        name = self.name_input.text.strip()

        try:
            capacity = int(
                self.capacity_input.text or 0
            )
        except ValueError:
            self.message_label.text = (
                "ΕΛΕΓΞΕ ΤΟ ΟΡΙΟ"
            )
            return

        success, message = (
            PositionService.update_position(
                position_id=self.position_id,
                name=name,
                capacity=capacity
            )
        )

        if not success:
            self.message_label.text = message
            return

        self.manager.current = "positions"

    def go_back(self, instance):
        self.manager.current = "positions"