from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup

from services.position_service import PositionService


class PositionsScreen(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        main_layout = BoxLayout(
            orientation="vertical",
            padding=25,
            spacing=10
        )

        title = Label(
            text="ΠΟΣΤΑ",
            font_size=28,
            size_hint_y=None,
            height=60
        )

        add_button = Button(
            text="+ ΝΕΟ ΠΟΣΤΟ",
            font_size=17,
            size_hint_y=None,
            height=55
        )

        add_button.bind(
            on_press=self.open_add_position
        )

        self.scroll = ScrollView()

        self.positions_layout = BoxLayout(
            orientation="vertical",
            spacing=8,
            size_hint_y=None
        )

        self.positions_layout.bind(
            minimum_height=self.positions_layout.setter(
                "height"
            )
        )

        self.scroll.add_widget(
            self.positions_layout
        )

        back_button = Button(
            text="ΠΙΣΩ",
            font_size=17,
            size_hint_y=None,
            height=55
        )

        back_button.bind(
            on_press=self.go_back
        )

        main_layout.add_widget(title)
        main_layout.add_widget(add_button)
        main_layout.add_widget(self.scroll)
        main_layout.add_widget(back_button)

        self.add_widget(main_layout)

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
                f"ΑΠΟΤΥΧΙΑ ΦΟΡΤΩΣΗΣ ΠΟΣΤΩΝ:\n{error}"
            )

    def refresh_positions(self):

        self.positions_layout.clear_widgets()

        positions = PositionService.get_positions()

        if not positions:
            label = Label(
                text="ΔΕΝ ΥΠΑΡΧΟΥΝ ΠΟΣΤΑ",
                size_hint_y=None,
                height=50
            )

            self.positions_layout.add_widget(label)
            return

        for position in positions:

            row = BoxLayout(
                orientation="horizontal",
                spacing=5,
                size_hint_y=None,
                height=65
            )

            if position.capacity == 0:
                capacity_text = "ΧΩΡΙΣ ΟΡΙΟ"
            else:
                capacity_text = (
                    f"ΟΡΙΟ: {position.capacity}"
                )

            info_label = Label(
                text=(
                    f"{position.name}\n"
                    f"{capacity_text}"
                ),
                font_size=16
            )

            edit_button = Button(
                text="ΕΠΕΞΕΡΓΑΣΙΑ",
                size_hint_x=0.32
            )

            delete_button = Button(
                text="ΔΙΑΓΡΑΦΗ",
                size_hint_x=0.28
            )

            edit_button.bind(
                on_press=lambda instance,
                position_id=position.id:
                self.open_edit_position(
                    position_id
                )
            )

            delete_button.bind(
                on_press=lambda instance,
                position_id=position.id:
                self.show_delete_confirmation(
                    position_id
                )
            )

            row.add_widget(info_label)
            row.add_widget(edit_button)
            row.add_widget(delete_button)

            self.positions_layout.add_widget(row)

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

    def show_delete_confirmation(
        self,
        position_id
    ):

        position = PositionService.get_position(
            position_id
        )

        if position is None:
            return

        content = BoxLayout(
            orientation="vertical",
            padding=15,
            spacing=10
        )

        message = Label(
            text=(
                f"ΘΕΛΕΙΣ ΝΑ ΔΙΑΓΡΑΨΕΙΣ "
                f"ΤΟ ΠΟΣΤΟ\n{position.name};"
            )
        )

        buttons = BoxLayout(
            orientation="horizontal",
            spacing=10,
            size_hint_y=None,
            height=55
        )

        no_button = Button(
            text="ΟΧΙ"
        )

        yes_button = Button(
            text="ΝΑΙ"
        )

        buttons.add_widget(no_button)
        buttons.add_widget(yes_button)

        content.add_widget(message)
        content.add_widget(buttons)

        popup = Popup(
            title="ΕΠΙΒΕΒΑΙΩΣΗ ΔΙΑΓΡΑΦΗΣ",
            content=content,
            size_hint=(0.85, 0.45),
            auto_dismiss=False
        )

        no_button.bind(
            on_press=popup.dismiss
        )

        def confirm_delete(instance):

            popup.dismiss()

            self.delete_position(
                position_id
            )

        yes_button.bind(
            on_press=confirm_delete
        )

        popup.open()

    def delete_position(
        self,
        position_id
    ):

        success, message = (
            PositionService.delete_position(
                position_id
            )
        )

        if success:
            self.refresh_positions()
            return

        self.show_message(message)

    def show_message(self, message):

        content = BoxLayout(
            orientation="vertical",
            padding=15,
            spacing=10
        )

        message_label = Label(
            text=message
        )

        ok_button = Button(
            text="OK",
            size_hint_y=None,
            height=50
        )

        content.add_widget(message_label)
        content.add_widget(ok_button)

        popup = Popup(
            title="ΠΡΟΣΟΧΗ",
            content=content,
            size_hint=(0.85, 0.45),
            auto_dismiss=False
        )

        ok_button.bind(
            on_press=popup.dismiss
        )

        popup.open()

    def go_back(self, instance):
        self.manager.current = "admin"