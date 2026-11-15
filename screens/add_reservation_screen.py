from kivy.graphics import Color, Rectangle, RoundedRectangle
from kivy.metrics import dp
from kivy.uix.scrollview import ScrollView
from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.spinner import Spinner, SpinnerOption
from kivy.uix.popup import Popup
from threading import Thread
from kivy.clock import Clock
from services.api_client import APIError

from widgets.uppercase_input import UppercaseTextInput
from services.reservation_service import ReservationService
from services.position_service import PositionService
from services.capacity_service import CapacityService


def rounded_surface(widget):
    with widget.canvas.before:
        Color(0.16, 0.16, 0.18, 1)
        bg = RoundedRectangle(
            pos=widget.pos,
            size=widget.size,
            radius=[dp(12)]
        )
    widget.bind(
        pos=lambda w, v: setattr(bg, "pos", v),
        size=lambda w, v: setattr(bg, "size", v)
    )


class RoundedSpinnerOption(SpinnerOption):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.background_normal = ""
        self.background_down = ""
        self.background_color = (0, 0, 0, 0)
        self.color = (1, 1, 1, 1)
        rounded_surface(self)

class AddReservationScreen(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.return_screen = "staff"
        self.reservation_service = ReservationService()
        self.is_saving = False
        self.is_loading = False
        self.load_generation = 0

        with self.canvas.before:
            Color(0.035, 0.035, 0.035, 1)
            self.background = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._update_background, size=self._update_background)

        main = BoxLayout(
            orientation="vertical",
            padding=[dp(16), dp(20), dp(16), dp(16)],
            spacing=dp(12),
        )
        club = Label(
            text="AFTER SUMMER CLUB", font_size=dp(12),
            color=(0.65, 0.65, 0.65, 1),
            size_hint_y=None, height=dp(24),
            halign="left", valign="middle",
        )
        club.bind(size=self._fit_label_text)
        main.add_widget(club)

        title = Label(
            text="ΠΡΟΣΘΗΚΗ ΚΡΑΤΗΣΗΣ", font_size=dp(28), bold=True,
            color=(1, 1, 1, 1), size_hint_y=None, height=dp(46),
            halign="left", valign="middle",
        )
        title.bind(size=self._fit_label_text)
        main.add_widget(title)

        scroll = ScrollView(do_scroll_x=False, bar_width=dp(4))
        fields = BoxLayout(
            orientation="vertical", spacing=dp(9),
            size_hint_y=None, padding=[0, dp(4), 0, dp(14)],
        )
        fields.bind(minimum_height=fields.setter("height"))

        self.name_input = UppercaseTextInput(
            hint_text="ΠΛΗΚΤΡΟΛΟΓΗΣΕ ΟΝΟΜΑ", multiline=False,
            **self._input_style(),
        )
        self.people_input = TextInput(
            hint_text="Π.Χ. 5", multiline=False,
            input_filter="int", input_type="number",
            **self._input_style(),
        )
        self.position_spinner = Spinner(
            text="ΕΠΙΛΕΞΕ ΠΟΣΤΟ", values=(),
            option_cls=RoundedSpinnerOption,
            font_size=dp(16), color=(1, 1, 1, 1),
            size_hint_y=None, height=dp(52),
            background_normal="", background_down="",
            background_color=(0, 0, 0, 0),
        )
        self.position_note_input = UppercaseTextInput(
            hint_text="Π.Χ. ΔΙΠΛΑ ΣΤΗΝ ΠΙΣΤΑ", multiline=False,
            **self._input_style(),
        )

        # Rounded backgrounds belong to containers, not TextInput canvases.
        for label, widget in (
            ("ΟΝΟΜΑ ΚΡΑΤΗΣΗΣ", self.name_input),
            ("ΑΡΙΘΜΟΣ ΑΤΟΜΩΝ", self.people_input),
            ("ΠΟΣΤΟ", self.position_spinner),
            ("ΣΗΜΕΙΩΣΗ ΠΟΣΤΟΥ (ΠΡΟΑΙΡΕΤΙΚΟ)", self.position_note_input),
        ):
            heading = Label(
                text=label,
                font_size=dp(13),
                color=(0.7, 0.7, 0.7, 1),
                size_hint_y=None,
                height=dp(28),
                halign="left",
                valign="middle",
            )
            heading.bind(size=self._fit_label_text)
            fields.add_widget(heading)

            container = BoxLayout(
                orientation="vertical",
                size_hint_y=None,
                height=dp(52),
            )
            rounded_surface(container)

            widget.size_hint_y = 1
            widget.background_color = (0, 0, 0, 0)
            container.add_widget(widget)
            fields.add_widget(container)

        scroll.add_widget(fields)
        main.add_widget(scroll)

        self.message_label = Label(
            text="", font_size=dp(13),
            color=(0.85, 0.75, 0.6, 1),
            size_hint_y=None, height=dp(42),
            halign="center", valign="middle",
        )
        self.message_label.bind(size=self._fit_label_text)
        main.add_widget(self.message_label)

        self.save_button = self._make_button("ΑΠΟΘΗΚΕΥΣΗ", (0.24, 0.24, 0.27, 1))
        self.save_button.bind(on_press=self.save_reservation)
        main.add_widget(self.save_button)

        back_button = self._make_button("ΠΙΣΩ", (0.17, 0.17, 0.19, 1))
        back_button.bind(on_press=self.go_back)
        main.add_widget(back_button)
        self.add_widget(main)

    @staticmethod
    def _fit_label_text(label, size):
        label.text_size = size

    @staticmethod
    def _input_style():
        return dict(
            size_hint_y=None, height=dp(52), font_size=dp(16),
            foreground_color=(1, 1, 1, 1),
            hint_text_color=(0.62, 0.62, 0.64, 1),
            background_normal="",
            background_active="",
            background_color=(0.16, 0.16, 0.18, 1),
            cursor_color=(1, 1, 1, 1),
            padding=[dp(14), dp(14), dp(14), dp(8)],
        )

    @staticmethod
    def _make_button(text, fill):
        button = Button(
            text=text, font_size=dp(16), bold=True,
            color=(1, 1, 1, 1),
            size_hint_y=None, height=dp(54),
            background_normal="", background_down="",
            background_color=(0, 0, 0, 0),
        )
        with button.canvas.before:
            Color(*fill)
            background = RoundedRectangle(
                pos=button.pos, size=button.size, radius=[dp(12)],
            )
        button.bind(
            pos=lambda widget, value: setattr(background, "pos", value),
            size=lambda widget, value: setattr(background, "size", value),
        )
        return button

    def _update_background(self, *args):
        self.background.pos = self.pos
        self.background.size = self.size

    def on_pre_enter(self, *args):

        self.name_input.text = ""
        self.people_input.text = ""
        self.position_note_input.text = ""

        self.position_spinner.text = "ΕΠΙΛΕΞΕ ΠΟΣΤΟ"
        self.position_spinner.values = ()

        self.message_label.text = ""

        self.load_positions_from_api()

    
    def load_positions_from_api(self):
        api = getattr(self.manager, "api_client", None)

        if api is None:
            self.message_label.text = "ΑΠΑΙΤΕΙΤΑΙ ΣΥΝΔΕΣΗ"
            return

        self.position_spinner.disabled = True
        self.save_button.disabled = True
        self.message_label.text = "ΦΟΡΤΩΣΗ ΠΟΣΤΩΝ..."

        Thread(
            target=self._load_positions_worker,
            args=(api,),
            daemon=True
        ).start()

    
    def _load_positions_worker(self, api):
        try:
            # Φόρτωση πόστων μέσω FastAPI
            PositionService.load_positions_from_api(api)

            # Φόρτωση χωρητικότητας μέσω FastAPI
            CapacityService.load_settings_from_api(api)

        except Exception as error:
            print(
                "LOAD RESERVATION SETTINGS ERROR:",
                repr(error),
                flush=True
            )

            Clock.schedule_once(
                lambda dt: self._load_positions_failed(),
                0
            )
            return

        Clock.schedule_once(
            lambda dt: self._load_positions_success(),
            0
        )


    def _load_positions_success(self):
        self.load_positions()
        self.position_spinner.disabled = False
        self.save_button.disabled = False
        self.message_label.text = ""

    def _load_positions_failed(self):
        self.position_spinner.disabled = True
        self.save_button.disabled = True
        self.message_label.text = "ΑΔΥΝΑΜΙΑ ΦΟΡΤΩΣΗΣ ΠΟΣΤΩΝ"


    def load_positions(self):

        positions = PositionService.get_positions()

        self.position_spinner.values = tuple(
            position.name
            for position in positions
        )

    def save_reservation(self, instance):

        if self.is_saving or self.save_button.disabled:
            return

        name = self.name_input.text.strip()
        people_text = self.people_input.text.strip()
        position = self.position_spinner.text
        position_note = self.position_note_input.text.strip().upper()

        if not name:
            self.message_label.text = (
                "ΓΡΑΨΕ ΟΝΟΜΑ"
            )
            return

        if not people_text:
            self.message_label.text = (
                "ΓΡΑΨΕ ΑΡΙΘΜΟ ΑΤΟΜΩΝ"
            )
            return

        if position not in self.position_spinner.values:
            self.message_label.text = (
                "ΕΠΙΛΕΞΕ ΠΟΣΤΟ"
            )
            return

        try:
            people = int(people_text)
        except ValueError:
            self.message_label.text = "ΜΗ ΕΓΚΥΡΟΣ ΑΡΙΘΜΟΣ ΑΤΟΜΩΝ"
            return

        if people <= 0:
            self.message_label.text = (
                "ΜΗ ΕΓΚΥΡΟΣ ΑΡΙΘΜΟΣ ΑΤΟΜΩΝ"
            )
            return

        capacity_result = (
            self.reservation_service.check_capacity(
                self.manager,
                people,
                position
            )
        )

        # Δεν επιτρέπεται η κράτηση
        if not capacity_result["allowed"]:

            self.show_blocked_popup(
                capacity_result["message"]
            )

            return

        # Επιτρέπεται αλλά υπάρχει προειδοποίηση
        if capacity_result["warning"]:

            self.show_warning_popup(
                capacity_result["message"],
                name,
                people,
                position,
                position_note
            )

            return

        # Καμία προειδοποίηση
        self.complete_reservation(
            name,
            people,
            position,
            position_note
        )

    

    
    def complete_reservation(
        self,
        name,
        people,
        position,
        position_note
    ):
        if self.is_saving:
            return

        manager = self.manager
        api = getattr(manager, "api_client", None)
        night = getattr(manager, "current_night", None)

        if api is None:
            self.message_label.text = "ΑΠΑΙΤΕΙΤΑΙ ΣΥΝΔΕΣΗ"
            return

        if night is None:
            self.message_label.text = "ΔΕΝ ΕΧΕΙ ΕΠΙΛΕΓΕΙ ΒΡΑΔΙΑ"
            return

        self.is_saving = True
        self.save_button.disabled = True
        self.message_label.text = "ΑΠΟΘΗΚΕΥΣΗ..."

        data = {
            "name": name,
            "people": people,
            "position": position,
            "position_note": position_note
        }

        Thread(
            target=self._save_reservation_worker,
            args=(api, night, data),
            daemon=True
        ).start()

    
    def _save_reservation_worker(self, api, night, data):
        try:
            response = api.create_reservation(
                night.id,
                data
            )
        except Exception as error:
            print("CREATE RESERVATION ERROR:", repr(error), flush=True)

            if isinstance(error, APIError):
                message = str(error)

                if error.status_code == 409:
                    message = "Η ΚΡΑΤΗΣΗ ΔΕΝ ΕΠΙΤΡΕΠΕΤΑΙ"
                elif error.status_code == 401:
                    message = "Η ΣΥΝΔΕΣΗ ΕΧΕΙ ΛΗΞΕΙ"
                elif error.status_code == 403:
                    message = "ΔΕΝ ΕΧΕΤΕ ΔΙΚΑΙΩΜΑ ΠΡΟΣΘΗΚΗΣ"
                elif error.status_code == 0:
                    message = (
                        "ΑΒΕΒΑΙΟ ΑΠΟΤΕΛΕΣΜΑ. "
                        "ΕΛΕΓΞΕ ΤΙΣ ΚΡΑΤΗΣΕΙΣ ΠΡΙΝ ΞΑΝΑΔΟΚΙΜΑΣΕΙΣ"
                    )
            else:
                message = (
                    "ΑΒΕΒΑΙΟ ΑΠΟΤΕΛΕΣΜΑ. "
                    "ΕΛΕΓΞΕ ΤΙΣ ΚΡΑΤΗΣΕΙΣ ΠΡΙΝ ΞΑΝΑΔΟΚΙΜΑΣΕΙΣ"
                )

            Clock.schedule_once(
                lambda dt, msg=message: self._reservation_save_failed(msg),
                0
            )
            return

        try:
            ReservationService.load_reservations(
                night,
                api_client=api
            )
        except Exception as error:
            print("RESERVATION REFRESH ERROR:", repr(error), flush=True)

            Clock.schedule_once(
                lambda dt: self._reservation_saved_with_warning(),
                0
            )
            return

        Clock.schedule_once(
            lambda dt: self._reservation_saved(response),
            0
        )

    def _reservation_saved_with_warning(self):
        self.is_saving = False
        self.save_button.disabled = False
        self.message_label.text = (
            "Η ΚΡΑΤΗΣΗ ΑΠΟΘΗΚΕΥΤΗΚΕ. "
            "Η ΛΙΣΤΑ ΔΕΝ ΑΝΑΝΕΩΘΗΚΕ"
        )

        self.name_input.text = ""
        self.people_input.text = ""
        self.position_note_input.text = ""
        self.position_spinner.text = "ΕΠΙΛΕΞΕ ΠΟΣΤΟ"


    def _reservation_saved(self, response):
        self.is_saving = False
        self.save_button.disabled = False
        self.message_label.text = ""

        self.name_input.text = ""
        self.people_input.text = ""
        self.position_note_input.text = ""
        self.position_spinner.text = "ΕΠΙΛΕΞΕ ΠΟΣΤΟ"

        self.manager.current = self.return_screen

    def _reservation_save_failed(self, message):
        self.is_saving = False
        self.save_button.disabled = False
        self.message_label.text = message


    def show_warning_popup(
        self,
        message,
        name,
        people,
        position,
        position_note
    ):

        content = BoxLayout(
            orientation="vertical",
            padding=15,
            spacing=10
        )

        message_label = Label(
            text=message
        )

        buttons_layout = BoxLayout(
            orientation="horizontal",
            spacing=10,
            size_hint_y=None,
            height=55
        )

        cancel_button = Button(
            text="ΑΚΥΡΩΣΗ"
        )

        continue_button = Button(
            text="ΣΥΝΕΧΕΙΑ"
        )

        buttons_layout.add_widget(
            cancel_button
        )

        buttons_layout.add_widget(
            continue_button
        )

        content.add_widget(message_label)
        content.add_widget(buttons_layout)

        popup = Popup(
            title="ΠΡΟΕΙΔΟΠΟΙΗΣΗ",
            content=content,
            size_hint=(0.9, 0.55),
            auto_dismiss=False
        )

        cancel_button.bind(
            on_press=popup.dismiss
        )

        def continue_reservation(instance):

            popup.dismiss()

            self.complete_reservation(
                name,
                people,
                position,
                position_note
            )

        continue_button.bind(
            on_press=continue_reservation
        )

        popup.open()


    def show_blocked_popup(self, message):

        content = BoxLayout(
            orientation="vertical",
            padding=15,
            spacing=10
        )

        message_label = Label(text=message)

        ok_button = Button(
            text="OK",
            size_hint_y=None,
            height=50
        )

        content.add_widget(message_label)
        content.add_widget(ok_button)

        popup = Popup(
            title="Η ΚΡΑΤΗΣΗ ΔΕΝ ΕΠΙΤΡΕΠΕΤΑΙ",
            content=content,
            size_hint=(0.85, 0.5),
            auto_dismiss=False
        )

        ok_button.bind(on_press=popup.dismiss)

        popup.open()


    def go_back(self, instance):
        if self.is_saving:
            return
        self.manager.current = self.return_screen
