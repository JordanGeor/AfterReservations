
import calendar
from datetime import date

from kivy.uix.popup import Popup
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.button import Button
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
        self.size_hint = (0.9, 0.75)
        self.auto_dismiss = True

        self.on_date_selected = on_date_selected

        initial_date = selected_date or date.today()
        self.year = initial_date.year
        self.month = initial_date.month

        self.layout = BoxLayout(
            orientation="vertical",
            padding=12,
            spacing=10
        )

        navigation = BoxLayout(
            size_hint_y=None,
            height=55,
            spacing=8
        )

        previous_button = Button(text="<")
        previous_button.bind(
            on_press=lambda instance: self.change_month(-1)
        )

        self.month_label = Label(
            font_size=18
        )

        next_button = Button(text=">")
        next_button.bind(
            on_press=lambda instance: self.change_month(1)
        )

        navigation.add_widget(previous_button)
        navigation.add_widget(self.month_label)
        navigation.add_widget(next_button)

        self.layout.add_widget(navigation)

        self.days_grid = GridLayout(
            cols=7,
            spacing=4
        )

        self.layout.add_widget(self.days_grid)

        cancel_button = Button(
            text="ΑΚΥΡΩΣΗ",
            size_hint_y=None,
            height=50
        )
        cancel_button.bind(
            on_press=lambda instance: self.dismiss()
        )

        self.layout.add_widget(cancel_button)
        self.content = self.layout

        self.refresh_calendar()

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
                Label(text=weekday)
            )

        weeks = calendar.monthcalendar(
            self.year,
            self.month
        )

        for week in weeks:
            for day in week:
                if day == 0:
                    self.days_grid.add_widget(
                        Label(text="")
                    )
                    continue

                
                day_date = date(
                    self.year,
                    self.month,
                    day
                )

                is_past = day_date < date.today()

                day_button = Button(
                    text=str(day),
                    disabled=is_past
                )

                if is_past:
                    day_button.background_normal = ""
                    day_button.background_disabled_normal = ""
                    day_button.background_color = (0.3, 0.3, 0.3, 0.35)
                    day_button.color = (0.6, 0.6, 0.6, 0.5)
                else:
                    day_button.bind(
                        on_press=lambda instance, d=day:
                        self.select_day(d)
                    )

                self.days_grid.add_widget(day_button)


    
    
    def select_day(self, day):
        selected = date(
            self.year,
            self.month,
            day
        )

        if selected < date.today():
            return

        self.on_date_selected(selected)
        self.dismiss()
