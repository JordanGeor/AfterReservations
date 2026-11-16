from datetime import datetime

from kivy.metrics import dp
from kivy.graphics import Color, Rectangle, RoundedRectangle
from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from widgets.hover_button import HoverButton as Button
from kivy.uix.scrollview import ScrollView

from services.night_service import NightService
from services.history_service import HistoryService


class SelectNightScreen(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.return_screen = "staff"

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
            text="ΕΠΙΛΟΓΗ ΒΡΑΔΙΑΣ",
            font_size=dp(27),
            bold=True,
            color=(1, 1, 1, 1),
            size_hint_y=None,
            height=dp(65)
        )
        main_layout.add_widget(title)

        scroll = ScrollView(
            do_scroll_x=False
        )

        self.nights_layout = BoxLayout(
            orientation="vertical",
            spacing=dp(10),
            size_hint_y=None
        )

        self.nights_layout.bind(
            minimum_height=self.nights_layout.setter("height")
        )

        scroll.add_widget(self.nights_layout)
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
    def _make_button(text, fill, height):
        button = Button(
            text=text,
            font_size=dp(15),
            bold=True,
            color=(1, 1, 1, 1),
            halign="center",
            valign="middle",
            size_hint_y=None,
            height=height,
            background_normal="",
            background_down="",
            background_color=(0, 0, 0, 0)
        )

        button.bind(
            size=lambda widget, value:
            setattr(widget, "text_size", (
                max(0, value[0] - dp(16)),
                value[1]
            ))
        )

        with button.canvas.before:
            Color(*fill)
            shape = RoundedRectangle(
                pos=button.pos,
                size=button.size,
                radius=[dp(14)]
            )

        button.bind(
            pos=lambda widget, value:
            setattr(shape, "pos", value),
            size=lambda widget, value:
            setattr(shape, "size", value)
        )

        return button

    def on_pre_enter(self, *args):
        NightService.load_nights(
            api_client=self.manager.api_client
        )
        self.refresh_nights()

    def refresh_nights(self):
        self.nights_layout.clear_widgets()

        nights = [
            night
            for night in NightService.get_nights()
            if not HistoryService.is_night_in_history(
                night
            )
        ]

        if not nights:
            self.nights_layout.add_widget(
                Label(
                    text="ΔΕΝ ΥΠΑΡΧΟΥΝ ΒΡΑΔΙΕΣ",
                    font_size=dp(16),
                    color=(0.7, 0.7, 0.7, 1),
                    size_hint_y=None,
                    height=dp(60)
                )
            )
            return

        days = {
            0: "ΔΕΥΤΕΡΑ",
            1: "ΤΡΙΤΗ",
            2: "ΤΕΤΑΡΤΗ",
            3: "ΠΕΜΠΤΗ",
            4: "ΠΑΡΑΣΚΕΥΗ",
            5: "ΣΑΒΒΑΤΟ",
            6: "ΚΥΡΙΑΚΗ"
        }

        for night in nights:
            date = datetime.strptime(
                night.date,
                "%d/%m/%Y"
            )

            button_text = (
                f"{days[date.weekday()]} "
                f"{date.strftime('%d/%m/%Y')}\n"
                f"{night.reservation_count} ΚΡΑΤΗΣΕΙΣ | "
                f"{night.total_people} ΑΤΟΜΑ"
            )

            button = self._make_button(
                button_text,
                (0.15, 0.15, 0.17, 1),
                dp(82)
            )

            button.bind(
                on_press=lambda instance, n=night:
                self.select_night(n)
            )

            self.nights_layout.add_widget(button)

    def select_night(self, night):
        self.manager.current_night = night
        self.manager.current = self.return_screen

    def go_back(self, instance):
        self.manager.current = self.return_screen