from datetime import datetime

from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.scrollview import ScrollView

from services.night_service import NightService
from services.history_service import HistoryService


class SelectNightScreen(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.return_screen = "staff"

        main_layout = BoxLayout(
            orientation="vertical",
            padding=25,
            spacing=10
        )

        title = Label(
            text="ΕΠΙΛΟΓΗ ΒΡΑΔΙΑΣ",
            font_size=28,
            size_hint_y=None,
            height=70
        )

        main_layout.add_widget(title)

        scroll = ScrollView()

        self.nights_layout = BoxLayout(
            orientation="vertical",
            spacing=10,
            size_hint_y=None
        )

        self.nights_layout.bind(
            minimum_height=self.nights_layout.setter("height")
        )

        scroll.add_widget(self.nights_layout)
        main_layout.add_widget(scroll)

        back_button = Button(
            text="ΠΙΣΩ",
            size_hint_y=None,
            height=55
        )
        back_button.bind(on_press=self.go_back)

        main_layout.add_widget(back_button)

        self.add_widget(main_layout)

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
                    size_hint_y=None,
                    height=60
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

            button = Button(
                text=button_text,
                size_hint_y=None,
                height=80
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