from threading import Thread
from kivy.clock import Clock
from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup


class UsersScreen(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        main_layout = BoxLayout(
            orientation="vertical",
            padding=25,
            spacing=10
        )

        title = Label(
            text="ΧΡΗΣΤΕΣ & ΡΟΛΟΙ",
            font_size=28,
            size_hint_y=None,
            height=70
        )

        main_layout.add_widget(title)

        add_user_button = Button(
            text="+ ΝΕΟΣ ΧΡΗΣΤΗΣ",
            font_size=18,
            size_hint_y=None,
            height=60
        )

        add_user_button.bind(
            on_press=self.open_add_user
        )

        main_layout.add_widget(add_user_button)

        scroll = ScrollView()

        self.users_layout = BoxLayout(
            orientation="vertical",
            spacing=10,
            size_hint_y=None
        )

        self.users_layout.bind(
            minimum_height=
            self.users_layout.setter("height")
        )

        scroll.add_widget(self.users_layout)
        main_layout.add_widget(scroll)

        back_button = Button(
            text="ΠΙΣΩ",
            size_hint_y=None,
            height=55
        )

        back_button.bind(
            on_press=self.go_back
        )

        main_layout.add_widget(back_button)

        self.add_widget(main_layout)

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

        for user in users:
            user_layout = BoxLayout(
                orientation="vertical",
                spacing=5,
                size_hint_y=None,
                height=115
            )

            user_label = Label(
                text=(
                    f"{user.get('name', '')}\n"
                    f"{role_names.get(user.get('role'), user.get('role', ''))}"
                ),
                size_hint_y=None,
                height=65
            )

            buttons_layout = BoxLayout(
                orientation="horizontal",
                spacing=5,
                size_hint_y=None,
                height=45
            )

            edit_button = Button(
                text="ΕΠΕΞΕΡΓΑΣΙΑ"
            )

            edit_button.bind(
                on_press=lambda instance, uid=user["id"]:
                    self.open_edit_user(uid)
            )

            delete_button = Button(
                text="ΔΙΑΓΡΑΦΗ",
                disabled=False
            )


            delete_button.bind(
                on_press=lambda instance, uid=user["id"], uname=user["name"]:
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
            padding=15,
            spacing=10
        )

        message = Label(
            text=(
                f"ΕΙΣΑΙ ΣΙΓΟΥΡΟΣ ΟΤΙ ΘΕΛΕΙΣ\n"
                f"ΝΑ ΔΙΑΓΡΑΨΕΙΣ ΤΟΝ ΧΡΗΣΤΗ\n"
                f"{user_name};"
            )
        )

        buttons = BoxLayout(
            spacing=10,
            size_hint_y=None,
            height=50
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
            title="ΔΙΑΓΡΑΦΗ ΧΡΗΣΤΗ",
            content=content,
            size_hint=(0.8, 0.45),
            auto_dismiss=False
        )

        no_button.bind(
            on_press=popup.dismiss
        )

        yes_button.bind(
            on_press=lambda instance:
            self.delete_user(user_id, popup)
        )

        popup.open()

    def delete_user(self, user_id, popup):

        api = getattr(self.manager, "api_client", None)

        if api is None:
            popup.dismiss()
            self.show_message("??? ??????? ??????? ?? ?? API")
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
            size_hint=(0.8, 0.4),
            auto_dismiss=False
        )

        ok_button.bind(
            on_press=popup.dismiss
        )

        popup.open()