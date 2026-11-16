from kivy.metrics import dp
from kivy.graphics import Color, Rectangle, RoundedRectangle
from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from widgets.hover_button import HoverButton as Button
from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup

from services.position_service import PositionService


class PositionsScreen(Screen):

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

        main_layout = BoxLayout(
            orientation="vertical",
            padding=[dp(20), dp(20), dp(20), dp(20)],
            spacing=dp(12)
        )

        title = Label(
            text="ΠΟΣΤΑ",
            font_size=dp(28),
            bold=True,
            color=(1, 1, 1, 1),
            size_hint_y=None,
            height=dp(65)
        )
        main_layout.add_widget(title)

        add_button = self._make_button(
            "+ ΝΕΟ ΠΟΣΤΟ",
            (0.24, 0.24, 0.27, 1),
            dp(58)
        )
        add_button.bind(on_press=self.open_add_position)
        main_layout.add_widget(add_button)

        self.scroll = ScrollView(
            do_scroll_x=False
        )

        self.positions_layout = BoxLayout(
            orientation="vertical",
            spacing=dp(12),
            size_hint_y=None,
            padding=[0, dp(8), 0, dp(8)]
        )

        self.positions_layout.bind(
            minimum_height=self.positions_layout.setter("height")
        )

        self.scroll.add_widget(self.positions_layout)
        main_layout.add_widget(self.scroll)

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
    def _make_button(cls, text, fill, height):
        button = Button(
            text=text,
            font_size=dp(14),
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
        api = self.manager.api_client

        if api is None:
            self.show_message("ΔΕΝ ΥΠΑΡΧΕΙ ΣΥΝΔΕΣΗ ΜΕ ΤΟ API")
            return

        try:
            PositionService.load_positions_from_api(api)
            self.refresh_positions()
        except Exception as error:
            self.show_message(
                f"ΑΠΟΤΥΧΙΑ ΦΟΡΤΩΣΗΣ ΠΟΣΤΩΝ:\\n{error}"
            )

    def refresh_positions(self):
        self.positions_layout.clear_widgets()
        positions = PositionService.get_positions()

        if not positions:
            label = Label(
                text="ΔΕΝ ΥΠΑΡΧΟΥΝ ΠΟΣΤΑ",
                font_size=dp(16),
                color=(0.75, 0.75, 0.75, 1),
                size_hint_y=None,
                height=dp(65)
            )
            self.positions_layout.add_widget(label)
            return

        for position in positions:
            card = BoxLayout(
                orientation="vertical",
                spacing=dp(10),
                padding=dp(12),
                size_hint_y=None,
                height=dp(132)
            )

            self._rounded_background(
                card,
                (0.12, 0.12, 0.14, 1)
            )

            capacity_text = (
                "ΧΩΡΙΣ ΟΡΙΟ"
                if position.capacity == 0
                else f"ΟΡΙΟ: {position.capacity}"
            )

            info_label = Label(
                text=f"{position.name} ({capacity_text})",
                font_size=dp(16),
                bold=True,
                color=(1, 1, 1, 1),
                halign="left",
                valign="middle",
                size_hint_y=None,
                height=dp(48)
            )

            info_label.bind(
                size=lambda widget, value:
                setattr(widget, "text_size", value)
            )

            buttons = BoxLayout(
                orientation="horizontal",
                spacing=dp(10),
                size_hint_y=None,
                height=dp(48)
            )

            edit_button = self._make_button(
                "ΕΠΕΞΕΡΓΑΣΙΑ",
                (0.25, 0.25, 0.29, 1),
                dp(48)
            )
            edit_button.size_hint_x = 0.55

            delete_button = self._make_button(
                "ΔΙΑΓΡΑΦΗ",
                (0.38, 0.16, 0.18, 1),
                dp(48)
            )
            delete_button.size_hint_x = 0.45

            edit_button.bind(
                on_press=lambda instance,
                position_id=position.id:
                self.open_edit_position(position_id)
            )

            delete_button.bind(
                on_press=lambda instance,
                position_id=position.id:
                self.show_delete_confirmation(position_id)
            )

            buttons.add_widget(edit_button)
            buttons.add_widget(delete_button)

            card.add_widget(info_label)
            card.add_widget(buttons)
            self.positions_layout.add_widget(card)

    def open_add_position(self, instance):
        self.manager.current = "add_position"

    def open_edit_position(
        self,
        position_id
    ):

        screen = self.manager.get_screen(
            "edit_position"
        )

        screen.position_id = position_id

        self.manager.current = "edit_position"

    def show_delete_confirmation(self, position_id):

        position = PositionService.get_position(position_id)

        if position is None:
            return

        content = BoxLayout(
            orientation="vertical",
            padding=dp(16),
            spacing=dp(12)
        )

        message = Label(
            text=(
                "ΕΙΣΑΙ ΣΙΓΟΥΡΟΣ ΟΤΙ ΘΕΛΕΙΣ\\n"
                "ΝΑ ΔΙΑΓΡΑΨΕΙΣ ΤΟ ΠΟΣΤΟ;\\n"
                f"{position.name}"
            ),
            font_size=dp(15),
            color=(1, 1, 1, 1),
            halign="center",
            valign="middle"
        )

        message.bind(
            size=lambda widget, value:
            setattr(widget, "text_size", value)
        )

        buttons = BoxLayout(
            orientation="horizontal",
            spacing=dp(10),
            size_hint_y=None,
            height=dp(52)
        )

        no_button = self._make_button(
            "ΟΧΙ",
            (0.24, 0.24, 0.27, 1),
            dp(52)
        )

        yes_button = self._make_button(
            "ΝΑΙ",
            (0.40, 0.16, 0.18, 1),
            dp(52)
        )

        buttons.add_widget(no_button)
        buttons.add_widget(yes_button)

        content.add_widget(message)
        content.add_widget(buttons)

        popup = Popup(
            title="ΔΙΑΓΡΑΦΗ ΠΟΣΤΟΥ",
            title_color=(1, 1, 1, 1),
            title_size=dp(18),
            separator_color=(0.4, 0.2, 0.2, 1),
            background="",
            background_color=(0, 0, 0, 0),
            content=content,
            size_hint=(0.88, 0.42),
            auto_dismiss=False
        )

        with popup.canvas.before:
            Color(0.09, 0.09, 0.10, 1)
            popup_shape = RoundedRectangle(
                pos=popup.pos,
                size=popup.size,
                radius=[dp(18)]
            )

        popup.bind(
            pos=lambda widget, value:
            setattr(popup_shape, "pos", value),
            size=lambda widget, value:
            setattr(popup_shape, "size", value)
        )

        no_button.bind(on_press=popup.dismiss)

        def confirm_delete(instance):
            popup.dismiss()
            self.delete_position(position_id)

        yes_button.bind(on_press=confirm_delete)

        popup.open()

    def delete_position(self, position_id):
        api = getattr(self.manager, "api_client", None)

        if api is None:
            self.show_message("ΑΠΑΙΤΕΙΤΑΙ ΣΥΝΔΕΣΗ")
            return

        try:
            api.delete_position(position_id)

            PositionService.load_positions_from_api(api)
            self.refresh_positions()

            self.show_message("ΤΟ ΠΟΣΤΟ ΔΙΑΓΡΑΦΗΚΕ")

        except Exception as error:
            self.show_message(
                f"ΑΠΟΤΥΧΙΑ ΔΙΑΓΡΑΦΗΣ ΠΟΣΤΟΥ:\n{error}"
            )

    def show_message(self, message):

        content = BoxLayout(
            orientation="vertical",
            padding=dp(16),
            spacing=dp(12)
        )

        message_label = Label(
            text=str(message),
            font_size=dp(15),
            color=(1, 1, 1, 1),
            halign="center",
            valign="middle"
        )

        message_label.bind(
            size=lambda widget, value:
            setattr(widget, "text_size", value)
        )

        ok_button = self._make_button(
            "OK",
            (0.24, 0.24, 0.27, 1),
            dp(52)
        )

        content.add_widget(message_label)
        content.add_widget(ok_button)

        popup = Popup(
            title="ΠΡΟΣΟΧΗ",
            title_color=(1, 1, 1, 1),
            title_size=dp(18),
            separator_color=(0.35, 0.35, 0.38, 1),
            background="",
            background_color=(0, 0, 0, 0),
            content=content,
            size_hint=(0.88, 0.40),
            auto_dismiss=False
        )

        with popup.canvas.before:
            Color(0.09, 0.09, 0.10, 1)
            popup_shape = RoundedRectangle(
                pos=popup.pos,
                size=popup.size,
                radius=[dp(18)]
            )

        popup.bind(
            pos=lambda widget, value:
            setattr(popup_shape, "pos", value),
            size=lambda widget, value:
            setattr(popup_shape, "size", value)
        )

        ok_button.bind(on_press=popup.dismiss)

        popup.open()

    def go_back(self, instance):
        self.manager.current = "admin"