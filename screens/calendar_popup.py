import calendar
from datetime import date

from kivy.metrics import dp
from kivy.graphics import Color, RoundedRectangle
from kivy.uix.popup import Popup
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from widgets.hover_button import HoverButton as Button
from kivy.uix.label import Label


class CalendarPopup(Popup):

    MONTHS = [
        "ΙΑΝΟΥΑΡΙΟΣ", "ΦΕΒΡΟΥΑΡΙΟΣ", "ΜΑΡΤΙΟΣ",
        "ΑΠΡΙΛΙΟΣ", "ΜΑΪΟΣ", "ΙΟΥΝΙΟΣ",
        "ΙΟΥΛΙΟΣ", "ΑΥΓΟΥΣΤΟΣ", "ΣΕΠΤΕΜΒΡΙΟΣ",
        "ΟΚΤΩΒΡΙΟΣ", "ΝΟΕΜΒΡΙΟΣ", "ΔΕΚΕΜΒΡΙΟΣ"
    ]

    def __init__(self, on_date_selected, selected_date=None, **kwargs):
        super().__init__(**kwargs)

        self.title = "ΕΠΙΛΟΓΗ ΗΜΕΡΟΜΗΝΙΑΣ"
        self.title_color = (1, 1, 1, 1)
        self.title_size = dp(18)
        self.separator_color = (0.35, 0.35, 0.38, 1)
        self.background = ""
        self.background_color = (0, 0, 0, 0)
        self.size_hint = (0.94, 0.76)

        # Rounded background for the entire popup.
        with self.canvas.before:
            Color(0.09, 0.09, 0.10, 1)
            popup_background = RoundedRectangle(
                pos=self.pos,
                size=self.size,
                radius=[dp(18)]
            )

        self.bind(
            pos=lambda widget, value: setattr(
                popup_background, "pos", value
            ),
            size=lambda widget, value: setattr(
                popup_background, "size", value
            )
        )
        self.auto_dismiss = True

        self.on_date_selected = on_date_selected

        initial_date = selected_date or date.today()
        self.year = initial_date.year
        self.month = initial_date.month

        self.layout = BoxLayout(
            orientation="vertical",
            padding=dp(12),
            spacing=dp(12)
        )

        navigation = BoxLayout(
            size_hint_y=None,
            height=dp(48),
            spacing=dp(8)
        )

        previous_button = self._make_button(
            "<", (0.20, 0.20, 0.23, 1)
        )
        previous_button.size_hint_x = None
        previous_button.width = dp(48)
        previous_button.bind(
            on_press=lambda instance: self.change_month(-1)
        )

        self.month_label = Label(
            font_size=dp(16),
            bold=True,
            color=(1, 1, 1, 1)
        )

        next_button = self._make_button(
            ">", (0.20, 0.20, 0.23, 1)
        )
        next_button.size_hint_x = None
        next_button.width = dp(48)
        next_button.bind(
            on_press=lambda instance: self.change_month(1)
        )

        navigation.add_widget(previous_button)
        navigation.add_widget(self.month_label)
        navigation.add_widget(next_button)
        self.layout.add_widget(navigation)

        self.days_grid = GridLayout(
            cols=7,
            spacing=dp(4)
        )
        self.layout.add_widget(self.days_grid)

        cancel_button = self._make_button(
            "ΑΚΥΡΩΣΗ", (0.22, 0.16, 0.18, 1)
        )
        cancel_button.size_hint_y = None
        cancel_button.height = dp(50)
        cancel_button.bind(
            on_press=lambda instance: self.dismiss()
        )
        self.layout.add_widget(cancel_button)

        self.content = self.layout
        self.refresh_calendar()

    @staticmethod
    def _make_button(text, fill, disabled=False):
        button = Button(
            text=text,
            font_size=dp(15),
            bold=True,
            color=(1, 1, 1, 1),
            background_normal="",
            background_down="",
            background_disabled_normal="",
            background_color=(0, 0, 0, 0),
            disabled=disabled
        )

        with button.canvas.before:
            Color(*fill)
            shape = RoundedRectangle(
                pos=button.pos,
                size=button.size,
                radius=[dp(9)]
            )

        button.bind(
            pos=lambda widget, value: setattr(
                shape, "pos", value
            ),
            size=lambda widget, value: setattr(
                shape, "size", value
            )
        )
        return button

    def change_month(self, offset):
        new_month = self.month + offset

        if new_month < 1:
            if self.year == 1:
                return
            self.year -= 1
            self.month = 12

        elif new_month > 12:
            if self.year == 9999:
                return
            self.year += 1
            self.month = 1

        else:
            self.month = new_month

        self.refresh_calendar()

    def refresh_calendar(self):
        self.month_label.text = (
            f"{self.MONTHS[self.month - 1]} {self.year}"
        )

        self.days_grid.clear_widgets()

        for weekday in ["Δ", "Τ", "Τ", "Π", "Π", "Σ", "Κ"]:
            self.days_grid.add_widget(
                Label(
                    text=weekday,
                    font_size=dp(13),
                    bold=True,
                    color=(0.70, 0.70, 0.72, 1)
                )
            )

        weeks = calendar.monthcalendar(
            self.year,
            self.month
        )

        today = date.today()

        for week in weeks:
            for day in week:
                if day == 0:
                    self.days_grid.add_widget(Label(text=""))
                    continue

                day_date = date(self.year, self.month, day)
                is_past = day_date < today
                is_today = day_date == today

                if is_past:
                    fill = (0.13, 0.13, 0.14, 1)
                elif is_today:
                    fill = (0.35, 0.42, 0.55, 1)
                else:
                    fill = (0.20, 0.20, 0.23, 1)

                day_button = self._make_button(
                    str(day),
                    fill,
                    disabled=is_past
                )

                if is_past:
                    day_button.color = (0.48, 0.48, 0.50, 1)
                else:
                    day_button.bind(
                        on_press=lambda instance, d=day:
                        self.select_day(d)
                    )

                self.days_grid.add_widget(day_button)

    def select_day(self, day):
        selected = date(self.year, self.month, day)

        if selected < date.today():
            return

        self.on_date_selected(selected)
        self.dismiss()
