from threading import Thread
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.graphics import Color, Rectangle, RoundedRectangle
from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from widgets.hover_button import HoverButton as Button
from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup


class UsersScreen(Screen):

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
            padding=[dp(20), dp(24), dp(20), dp(20)],
            spacing=dp(14)
        )

        title = Label(
            text="ΧΡΗΣΤΕΣ & ΡΟΛΟΙ",
            font_size=dp(27),
            bold=True,
            color=(1, 1, 1, 1),
            size_hint_y=None,
            height=dp(65)
        )
        main_layout.add_widget(title)

        add_user_button = self._make_button(
            "+ ΝΕΟΣ ΧΡΗΣΤΗΣ",
            (0.24, 0.24, 0.27, 1),
            dp(60)
        )
        add_user_button.bind(on_press=self.open_add_user)
        main_layout.add_widget(add_user_button)

        scroll = ScrollView(do_scroll_x=False)

        self.users_layout = BoxLayout(
            orientation="vertical",
            spacing=dp(12),
            size_hint_y=None
        )

        self.users_layout.bind(
            minimum_height=self.users_layout.setter("height")
        )

        scroll.add_widget(self.users_layout)
        main_layout.add_widget(scroll)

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
    def _rounded_background(widget, fill, radius=14):
        with widget.canvas.before:
            Color(*fill)
            shape = RoundedRectangle(
                pos=widget.pos,
                size=widget.size,
                radius=[dp(radius)]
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
            background_disabled_normal="",
            background_color=(0, 0, 0, 0)
        )

        cls._rounded_background(button, fill, 12)
        return button

    def on_pre_enter(self, *args):
        self.load_users_from_api()

    def load_users_from_api(self):
        api = getattr(self.manager, "api_client", None)

        if api is None:
            self.show_message("ΔΕΝ ΥΠΑΡΧΕΙ ΣΥΝΔΕΣΗ ΜΕ ΤΟ API")
            return

        def worker():
            try:
                result = api.get_users()
                users = result.get("users", [])

                Clock.schedule_once(
                    lambda dt: self.refresh_users(users),
                    0
                )

            except Exception as error:
                message = str(error)

                Clock.schedule_once(
                    lambda dt: self.show_message(message),
                    0
                )

        Thread(target=worker, daemon=True).start()

    def refresh_users(self, users=None):
        self.users_layout.clear_widgets()

        if users is None:
            self.load_users_from_api()
            return

        role_names = {
            "admin": "ΔΙΑΧΕΙΡΙΣΤΗΣ",
            "staff": "ΠΡΟΣΩΠΙΚΟ",
            "reception": "ΥΠΟΔΟΧΗ"
        }

        if not users:
            self.users_layout.add_widget(
                Label(
                    text="ΔΕΝ ΥΠΑΡΧΟΥΝ ΧΡΗΣΤΕΣ",
                    color=(0.7, 0.7, 0.7, 1),
                    size_hint_y=None,
                    height=dp(60)
                )
            )
            return

        for user in users:
            user_layout = BoxLayout(
                orientation="vertical",
                padding=dp(12),
                spacing=dp(8),
                size_hint_y=None,
                height=dp(126)
            )

            self._rounded_background(
                user_layout,
                (0.14, 0.14, 0.16, 1),
                14
            )

            user_label = Label(
                text=(
                    f"{user.get('name', '')}\n"
                    f"{role_names.get(user.get('role'), user.get('role', ''))}"
                ),
                font_size=dp(15),
                bold=True,
                color=(1, 1, 1, 1),
                halign="left",
                valign="middle",
                size_hint_y=None,
                height=dp(48)
            )

            user_label.bind(
                size=lambda widget, value:
                setattr(widget, "text_size", value)
            )

            buttons_layout = BoxLayout(
                orientation="horizontal",
                spacing=dp(8),
                size_hint_y=None,
                height=dp(46)
            )

            edit_button = self._make_button(
                "ΕΠΕΞΕΡΓΑΣΙΑ",
                (0.25, 0.25, 0.28, 1),
                dp(46)
            )

            edit_button.bind(
                on_press=lambda instance, uid=user["id"]:
                self.open_edit_user(uid)
            )

            delete_button = self._make_button(
                "ΔΙΑΓΡΑΦΗ",
                (0.34, 0.16, 0.18, 1),
                dp(46)
            )

            delete_button.bind(
                on_press=lambda instance, uid=user["id"],
                uname=user["name"]:
                self.show_delete_confirmation(uid, uname)
            )

            buttons_layout.add_widget(edit_button)
            buttons_layout.add_widget(delete_button)

            user_layout.add_widget(user_label)
            user_layout.add_widget(buttons_layout)
            self.users_layout.add_widget(user_layout)

    def go_back(self, instance):
        self.manager.current = "admin"

    def open_add_user(self, instance):
        self.manager.current = "add_user"

    def open_edit_user(self, user_id):
        screen = self.manager.get_screen(
            "edit_user"
        )

        screen.load_user(user_id)

        self.manager.current = "edit_user"

    def show_delete_confirmation(self, user_id, user_name):

        if not user_id or not user_name:
            return

        content = BoxLayout(
            orientation="vertical",
            padding=dp(16),
            spacing=dp(12)
        )

        message = Label(
            text=(
                "ΕΙΣΑΙ ΣΙΓΟΥΡΟΣ ΟΤΙ ΘΕΛΕΙΣ"
                "ΝΑ ΔΙΑΓΡΑΨΕΙΣ ΤΟΝ ΧΡΗΣΤΗ;"
                f"{user_name}"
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
            title="ΔΙΑΓΡΑΦΗ ΧΡΗΣΤΗ",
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

        yes_button.bind(
            on_press=lambda instance:
            self.delete_user(user_id, popup)
        )

        popup.open()

    def delete_user(self, user_id, popup):

        api = getattr(self.manager, "api_client", None)

        if api is None:
            popup.dismiss()
            self.show_message("ΔΕΝ ΥΠΑΡΧΕΙ ΣΥΝΔΕΣΗ ΜΕ ΤΟ API")
            return

        if getattr(self, "_delete_in_progress", False):
            return

        self._delete_in_progress = True

        def worker():
            try:
                api.delete_user(user_id)

                def on_success(dt):
                    self._delete_in_progress = False
                    popup.dismiss()
                    self.load_users_from_api()

                Clock.schedule_once(on_success, 0)

            except Exception as error:
                message = str(error)

                def on_error(dt):
                    self._delete_in_progress = False
                    popup.dismiss()
                    self.show_message(message)

                Clock.schedule_once(on_error, 0)

        Thread(target=worker, daemon=True).start()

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
