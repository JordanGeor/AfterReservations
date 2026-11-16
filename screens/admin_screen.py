
from datetime import datetime

from pathlib import Path

from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.image import Image
from kivy.uix.floatlayout import FloatLayout
from kivy.graphics import RoundedRectangle
from kivy.metrics import dp
from kivy.graphics import Color, Rectangle
from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from widgets.hover_button import HoverButton as Button

from services.reservation_service import ReservationService


class AdminScreen(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.reservation_service = ReservationService()

        with self.canvas.before:
            Color(0.035, 0.035, 0.035, 1)
            self.background = Rectangle(
                pos=self.pos,
                size=self.size
            )

        self.bind(
            pos=self._update_background,
            size=self._update_background
        )

        scroll = ScrollView(
            do_scroll_x=False,
            bar_width=dp(4)
        )

        self.main_layout = BoxLayout(
            orientation="vertical",
            padding=[dp(16), dp(22), dp(16), dp(24)],
            spacing=dp(14),
            size_hint_y=None
        )
        self.main_layout.bind(
            minimum_height=self.main_layout.setter("height")
        )

        # Κεφαλίδα
        header = BoxLayout(
            orientation="vertical",
            spacing=dp(3),
            size_hint_y=None,
            height=dp(105)
        )

        club_label = Label(
            text="AFTER SUMMER CLUB",
            font_size=dp(12),
            color=(0.65, 0.65, 0.65, 1),
            size_hint_y=None,
            height=dp(24),
            halign="left",
            valign="middle"
        )

        title = Label(
            text="Διαχείριση",
            font_size=dp(29),
            bold=True,
            color=(1, 1, 1, 1),
            size_hint_y=None,
            height=dp(44),
            halign="left",
            valign="middle"
        )

        self.user_label = Label(
            text="ADMIN",
            font_size=dp(14),
            color=(0.7, 0.7, 0.7, 1),
            size_hint_y=None,
            height=dp(30),
            halign="left",
            valign="middle"
        )

        for label in (club_label, title, self.user_label):
            label.bind(
                size=lambda instance, size:
                    setattr(instance, "text_size", size)
            )
            header.add_widget(label)

        self.main_layout.add_widget(header)

        # Επιλεγμένη βραδιά
        night_card = self.make_card(height=dp(95))

        night_card.add_widget(
            Label(
                text="ΕΠΙΛΕΓΜΕΝΗ ΒΡΑΔΙΑ",
                font_size=dp(13),
                color=(0.7, 0.7, 0.7, 1)
            )
        )

        self.night_label = Label(
            text="ΔΕΝ ΕΧΕΙ ΕΠΙΛΕΓΕΙ ΒΡΑΔΙΑ",
            font_size=dp(17),
            bold=True,
            color=(1, 1, 1, 1)
        )
        night_card.add_widget(self.night_label)

        self.main_layout.add_widget(night_card)

        # Μετρητές
        counters = GridLayout(
            cols=3,
            spacing=dp(8),
            size_hint_y=None,
            height=dp(100)
        )

        self.reservations_counter = self.make_counter(
            counters, "ΚΡΑΤΗΣΕΙΣ"
        )
        self.people_counter = self.make_counter(
            counters, "ΑΤΟΜΑ"
        )
        self.checked_counter = self.make_counter(
            counters, "CHECK"
        )

        self.main_layout.add_widget(counters)

        self.add_section("ΚΡΑΤΗΣΕΙΣ")

        reservation_grid = self.make_button_grid()

        self.add_grid_button(
            reservation_grid, "ΝΕΑ ΒΡΑΔΙΑ", self.open_night
        )
        self.add_grid_button(
            reservation_grid, "ΕΠΙΛΟΓΗ ΒΡΑΔΙΑΣ", self.select_night
        )
        self.add_grid_button(
            reservation_grid, "ΚΡΑΤΗΣΕΙΣ", self.open_view_reservations
        )
        self.add_grid_button(
            reservation_grid, "ΠΡΟΣΘΗΚΗ", self.open_add
        )
        self.add_grid_button(
            reservation_grid, "ΕΠΕΞΕΡΓΑΣΙΑ",
            self.open_edit_reservations
        )
        self.add_grid_button(
            reservation_grid, "ΑΚΥΡΩΣΗ",
            self.open_cancel_reservations
        )
        self.add_grid_button(
            reservation_grid, "CHECK",
            self.open_check_reservations
        )

        self.main_layout.add_widget(reservation_grid)

        self.add_section("ΔΙΑΧΕΙΡΙΣΗ ΚΑΤΑΣΤΗΜΑΤΟΣ")

        admin_grid = self.make_button_grid()

        self.add_grid_button(
            admin_grid, "ΧΡΗΣΤΕΣ & ΡΟΛΟΙ", self.open_users
        )
        self.add_grid_button(
            admin_grid, "ΠΟΣΤΑ", self.open_positions
        )
        self.add_grid_button(
            admin_grid, "ΧΩΡΗΤΙΚΟΤΗΤΑ", self.open_capacity
        )
        self.add_grid_button(
            admin_grid, "ΙΣΤΟΡΙΚΟ", self.open_history
        )

        self.main_layout.add_widget(admin_grid)

                # Κουμπί αποσύνδεσης
        logout_button = Button(
            text="",
            size_hint_y=None,
            height=dp(55),
            background_normal="",
            background_color=(0.20, 0.13, 0.15, 1)
        )

        logout_button.background_color = (0, 0, 0, 0)

        with logout_button.canvas.before:
            Color(0.20, 0.13, 0.15, 1)
            logout_background = RoundedRectangle(
                pos=logout_button.pos,
                size=logout_button.size,
                radius=[dp(12)]
            )

        logout_button.bind(
            pos=lambda widget, value: setattr(
                logout_background, "pos", value
            ),
            size=lambda widget, value: setattr(
                logout_background, "size", value
            )
        )

        logout_anchor = AnchorLayout(
            anchor_x="center",
            anchor_y="center",
            size_hint=(None, None)
        )

        logout_content = BoxLayout(
            orientation="horizontal",
            spacing=dp(10),
            size_hint=(None, None),
            height=dp(30)
        )

        logout_icon = Image(
            source=str(
                Path(__file__).resolve().parent.parent
                / "assets" / "icons" / "log-out.png"
            ),
            size_hint=(None, None),
            size=(dp(24), dp(24)),
            fit_mode="contain"
        )

        logout_text = Label(
            text="ΑΠΟΣΥΝΔΕΣΗ",
            font_size=dp(16),
            bold=True,
            color=(1, 0.75, 0.75, 1),
            size_hint=(None, None),
            height=dp(30)
        )

        logout_text.texture_update()
        logout_text.width = logout_text.texture_size[0]

        logout_content.width = (
            logout_icon.width
            + dp(10)
            + logout_text.width
        )

        logout_content.add_widget(logout_icon)
        logout_content.add_widget(logout_text)

        logout_anchor.add_widget(logout_content)
        logout_button.add_widget(logout_anchor)

        def update_logout_layout(*args):
            logout_anchor.pos = logout_button.pos
            logout_anchor.size = logout_button.size

        logout_button.bind(
            pos=update_logout_layout,
            size=update_logout_layout
        )

        update_logout_layout()

        logout_button.bind(on_press=self.logout)
        self.main_layout.add_widget(logout_button)

        scroll.add_widget(self.main_layout)
        self.add_widget(scroll)

    def _update_background(self, *args):
        self.background.pos = self.pos
        self.background.size = self.size

    def make_card(self, height):
        card = BoxLayout(
            orientation="vertical",
            padding=dp(12),
            size_hint_y=None,
            height=height
        )

        with card.canvas.before:
            Color(0.14, 0.14, 0.16, 1)
            rectangle = RoundedRectangle(
                pos=card.pos,
                size=card.size,
                radius=[dp(12)]
            )

        card.bind(
            pos=lambda instance, value:
                setattr(rectangle, "pos", value),
            size=lambda instance, value:
                setattr(rectangle, "size", value)
        )

        return card

    def make_counter(self, parent, title):
        card = self.make_card(dp(100))

        value_label = Label(
            text="0",
            font_size=dp(28),
            bold=True,
            color=(1, 1, 1, 1)
        )

        title_label = Label(
            text=title,
            font_size=dp(11),
            color=(0.7, 0.7, 0.7, 1)
        )

        card.add_widget(value_label)
        card.add_widget(title_label)
        parent.add_widget(card)

        return value_label

    def add_section(self, title):
        self.main_layout.add_widget(
            Label(
                text=title,
                font_size=dp(16),
                bold=True,
                color=(1, 1, 1, 1),
                size_hint_y=None,
                height=dp(35)
            )
        )

    def make_button_grid(self):
        grid = GridLayout(
            cols=2,
            spacing=dp(9),
            size_hint_y=None,
            row_default_height=dp(78),
            row_force_default=True
        )
        grid.bind(
            minimum_height=grid.setter("height")
        )
        return grid

    def add_grid_button(self, grid, text, callback):
        icons = {
            "ΝΕΑ ΒΡΑΔΙΑ": "calendar-plus",
            "ΕΠΙΛΟΓΗ ΒΡΑΔΙΑΣ": "calendar-search",
            "ΚΡΑΤΗΣΕΙΣ": "clipboard-list",
            "ΠΡΟΣΘΗΚΗ": "plus",
            "ΕΠΕΞΕΡΓΑΣΙΑ": "pencil",
            "ΑΚΥΡΩΣΗ": "x-circle",
            "CHECK": "check-check",
            "ΧΡΗΣΤΕΣ & ΡΟΛΟΙ": "users",
            "ΠΟΣΤΑ": "layout-grid",
            "ΧΩΡΗΤΙΚΟΤΗΤΑ": "sliders-horizontal",
            "ΙΣΤΟΡΙΚΟ": "history"
        }

        button = Button(
            text="",
            background_normal="",
            background_color=(0, 0, 0, 0)
        )

        with button.canvas.before:
            background_color = Color(0.17, 0.17, 0.19, 1)
            background = RoundedRectangle(
                pos=button.pos,
                size=button.size,
                radius=[dp(12)]
            )

        def update_button_state(instance, state):
            if state == "down":
                background_color.rgba = (0.10, 0.10, 0.12, 1)
            else:
                background_color.rgba = (0.17, 0.17, 0.19, 1)

        button.bind(state=update_button_state)

        button.bind(
            pos=lambda instance, value:
                setattr(background, "pos", value),
            size=lambda instance, value:
                setattr(background, "size", value)
        )

        content = FloatLayout(
            size_hint=(1, 1)
        )

        icon_path = (
            Path(__file__).resolve().parent.parent
            / "assets" / "icons"
            / f"{icons[text]}.png"
        )

        icon = Image(
            source=str(icon_path),
            fit_mode="contain",
            size_hint=(None, None),
            size=(dp(27), dp(27))
        )

        title = Label(
            text=text,
            font_size=dp(12),
            bold=True,
            color=(1, 1, 1, 1),
            size_hint=(None, None),
            size=(dp(140), dp(32)),
            halign="center",
            valign="middle"
        )

        title.text_size = title.size

        content.add_widget(icon)
        content.add_widget(title)

        def update_content(*args):
            content.pos = button.pos
            content.size = button.size
            icon.center_x = button.center_x
            icon.center_y = button.center_y + dp(13)
            title.width = max(dp(40), button.width - dp(8))
            title.text_size = title.size
            title.center_x = button.center_x
            title.center_y = button.center_y - dp(20)

        button.bind(
            pos=update_content,
            size=update_content
        )

        update_content()

        button.add_widget(content)
        button.bind(on_press=callback)
        grid.add_widget(button)

    def on_pre_enter(self, *args):
        self.update_user()
        self.update_night()
        self.update_counters()

    def update_night(self):
        night = getattr(self.manager, "current_night", None)

        if night is None:
            self.night_label.text = (
                "ΔΕΝ ΕΧΕΙ ΕΠΙΛΕΓΕΙ ΒΡΑΔΙΑ"
            )
            return

        date = datetime.strptime(night.date, "%d/%m/%Y")

        days = {
            0: "ΔΕΥΤΕΡΑ",
            1: "ΤΡΙΤΗ",
            2: "ΤΕΤΑΡΤΗ",
            3: "ΠΕΜΠΤΗ",
            4: "ΠΑΡΑΣΚΕΥΗ",
            5: "ΣΑΒΒΑΤΟ",
            6: "ΚΥΡΙΑΚΗ"
        }

        self.night_label.text = (
            f"{days[date.weekday()]} "
            f"{date.strftime('%d/%m/%Y')}"
        )

    def update_user(self):
        user = getattr(self.manager, "current_user", None)

        if user:
            self.user_label.text = (
                f'{user["name"]} • ADMIN'
            )

    def update_counters(self):
        reservations, people, checked = (
            self.reservation_service.get_totals(self.manager)
        )

        self.reservations_counter.text = str(reservations)
        self.people_counter.text = str(people)
        self.checked_counter.text = str(checked)

    def open_night(self, instance):
        screen = self.manager.get_screen("new_night")
        screen.return_screen = "admin"
        self.manager.current = "new_night"

    def select_night(self, instance):
        screen = self.manager.get_screen("select_night")
        screen.return_screen = "admin"
        self.manager.current = "select_night"

    def open_view_reservations(self, instance):
        screen = self.manager.get_screen("reservations")
        screen.return_screen = "admin"
        screen.mode = "view"
        self.manager.current = "reservations"

    def open_edit_reservations(self, instance):
        screen = self.manager.get_screen("reservations")
        screen.return_screen = "admin"
        screen.mode = "edit"
        self.manager.current = "reservations"

    def open_cancel_reservations(self, instance):
        screen = self.manager.get_screen("reservations")
        screen.return_screen = "admin"
        screen.mode = "cancel"
        self.manager.current = "reservations"

    def open_check_reservations(self, instance):
        screen = self.manager.get_screen("reservations")
        screen.return_screen = "admin"
        screen.mode = "check"
        self.manager.current = "reservations"

    def open_add(self, instance):
        screen = self.manager.get_screen("add_reservation")
        screen.return_screen = "admin"
        self.manager.current = "add_reservation"

    def open_users(self, instance):
        self.manager.current = "users"

    def open_capacity(self, instance):
        self.manager.current = "capacity"

    def open_history(self, instance):
        self.manager.current = "history"

    def open_positions(self, instance):
        self.manager.current = "positions"

    def logout(self, instance):
        self.manager.current_user = None
        self.manager.current = "login"
