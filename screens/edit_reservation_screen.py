from kivy.graphics import Color, Rectangle, RoundedRectangle
from kivy.metrics import dp
from kivy.uix.scrollview import ScrollView
from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from widgets.hover_button import HoverButton as Button
from widgets.hover_spinner import HoverSpinner as Spinner
from widgets.dark_spinner_option import DarkSpinnerOption
from kivy.uix.popup import Popup
from threading import Thread
from kivy.clock import Clock
from services.api_client import APIError

from widgets.uppercase_input import UppercaseTextInput
from services.reservation_service import ReservationService
from services.position_service import PositionService


class EditReservationScreen(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.return_screen = "reservations"
        self.reservation_service = ReservationService()
        self.reservation_id = None
        self.is_saving = False

        with self.canvas.before:
            Color(0.035, 0.035, 0.035, 1)
            self.background = Rectangle(pos=self.pos, size=self.size)

        self.bind(
            pos=self._update_background,
            size=self._update_background
        )

        main = BoxLayout(
            orientation="vertical",
            padding=[dp(16), dp(20), dp(16), dp(16)],
            spacing=dp(12)
        )

        club = Label(
            text="AFTER SUMMER CLUB",
            font_size=dp(12),
            color=(0.65, 0.65, 0.65, 1),
            size_hint_y=None,
            height=dp(24),
            halign="left",
            valign="middle"
        )
        club.bind(size=self._fit_label_text)
        main.add_widget(club)

        title = Label(
            text="ΕΠΕΞΕΡΓΑΣΙΑ ΚΡΑΤΗΣΗΣ",
            font_size=dp(28),
            bold=True,
            color=(1, 1, 1, 1),
            size_hint_y=None,
            height=dp(46),
            halign="left",
            valign="middle"
        )
        title.bind(size=self._fit_label_text)
        main.add_widget(title)

        scroll = ScrollView(do_scroll_x=False, bar_width=dp(4))
        fields = BoxLayout(
            orientation="vertical",
            spacing=dp(9),
            size_hint_y=None,
            padding=[0, dp(4), 0, dp(14)]
        )
        fields.bind(minimum_height=fields.setter("height"))

        self.name_input = UppercaseTextInput(
            multiline=False,
            **self._input_style()
        )

        self.people_input = TextInput(
            multiline=False,
            input_filter="int",
            input_type="number",
            **self._input_style()
        )

        self.position_spinner = Spinner(
            text="ΕΠΙΛΕΞΕ ΠΟΣΤΟ",
            values=(),
            font_size=dp(16),
            color=(1, 1, 1, 1),
            background_normal="",
            background_down="",
            background_color=(0, 0, 0, 0),
            option_cls=DarkSpinnerOption
        )

        self.position_note_input = UppercaseTextInput(
            hint_text="Π.Χ. 12 Ή ΔΙΠΛΑ ΣΤΗΝ ΠΙΣΤΑ",
            multiline=False,
            **self._input_style()
        )

        for label, widget in (
            ("ΟΝΟΜΑ ΚΡΑΤΗΣΗΣ", self.name_input),
            ("ΑΡΙΘΜΟΣ ΑΤΟΜΩΝ", self.people_input),
            ("ΠΟΣΤΟ", self.position_spinner),
            ("ΣΗΜΕΙΩΣΗ ΠΟΣΤΟΥ (ΠΡΟΑΙΡΕΤΙΚΟ)", self.position_note_input)
        ):
            heading = Label(
                text=label,
                font_size=dp(13),
                color=(0.7, 0.7, 0.7, 1),
                size_hint_y=None,
                height=dp(28),
                halign="left",
                valign="middle"
            )
            heading.bind(size=self._fit_label_text)
            fields.add_widget(heading)

            container = BoxLayout(
                orientation="vertical",
                size_hint_y=None,
                height=dp(52)
            )
            self._rounded_surface(container)

            widget.size_hint_y = 1
            widget.background_color = (0, 0, 0, 0)

            container.add_widget(widget)
            fields.add_widget(container)

        scroll.add_widget(fields)
        main.add_widget(scroll)

        self.message_label = Label(
            text="",
            font_size=dp(13),
            color=(0.85, 0.75, 0.6, 1),
            size_hint_y=None,
            height=dp(42)
        )
        main.add_widget(self.message_label)

        self.save_button = self._make_button(
            "ΑΠΟΘΗΚΕΥΣΗ ΑΛΛΑΓΩΝ",
            (0.24, 0.24, 0.27, 1)
        )
        self.save_button.bind(on_press=self.save_changes)
        main.add_widget(self.save_button)

        back_button = self._make_button(
            "ΠΙΣΩ",
            (0.17, 0.17, 0.19, 1)
        )
        back_button.bind(on_press=self.go_back)
        main.add_widget(back_button)

        self.add_widget(main)

    @staticmethod
    def _fit_label_text(label, size):
        label.text_size = size

    @staticmethod
    def _input_style():
        return dict(
            size_hint_y=None,
            height=dp(52),
            font_size=dp(16),
            foreground_color=(1, 1, 1, 1),
            hint_text_color=(0.62, 0.62, 0.64, 1),
            background_normal="",
            background_active="",
            background_color=(0, 0, 0, 0),
            cursor_color=(1, 1, 1, 1),
            padding=[dp(14), dp(14), dp(14), dp(8)]
        )

    @staticmethod
    def _rounded_surface(widget):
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

    @staticmethod
    def _make_button(text, fill):
        button = Button(
            text=text,
            font_size=dp(16),
            bold=True,
            color=(1, 1, 1, 1),
            size_hint_y=None,
            height=dp(54),
            background_normal="",
            background_down="",
            background_color=(0, 0, 0, 0)
        )
        with button.canvas.before:
            Color(*fill)
            bg = RoundedRectangle(
                pos=button.pos,
                size=button.size,
                radius=[dp(12)]
            )
        button.bind(
            pos=lambda w, v: setattr(bg, "pos", v),
            size=lambda w, v: setattr(bg, "size", v)
        )
        return button

    def _update_background(self, *args):
        self.background.pos = self.pos
        self.background.size = self.size

    def load_positions(self):

        positions = PositionService.get_positions()

        self.position_spinner.values = tuple(
            position.name
            for position in positions
        )

    def load_reservation(self, reservation_id):

        self.load_positions()
        self.message_label.text = ""

        reservation = (
            self.reservation_service.get_reservation(
                self.manager,
                reservation_id
            )
        )

        if reservation is None:
            self.message_label.text = (
                "Η ΚΡΑΤΗΣΗ ΔΕΝ ΒΡΕΘΗΚΕ"
            )
            return

        self.reservation_id = reservation_id

        self.name_input.text = reservation.name

        self.people_input.text = str(
            reservation.people
        )

        self.position_spinner.text = (
            reservation.position
        )

        self.position_note_input.text = getattr(
            reservation,
            "position_note",
            ""
        )

    def save_changes(self, instance):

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

        if position == "ΕΠΙΛΕΞΕ ΠΟΣΤΟ":
            self.message_label.text = (
                "ΕΠΙΛΕΞΕ ΠΟΣΤΟ"
            )
            return

        people = int(people_text)

        if people <= 0:
            self.message_label.text = (
                "ΜΗ ΕΓΚΥΡΟΣ ΑΡΙΘΜΟΣ ΑΤΟΜΩΝ"
            )
            return

        capacity_result = (
            self.reservation_service.check_capacity(
                self.manager,
                people,
                position,
                exclude_reservation_id=self.reservation_id
            )
        )

        # Η αλλαγή ξεπερνά όριο
        # και υπάρχει μπλοκάρισμα.
        if not capacity_result["allowed"]:

            self.show_blocked_popup(
                capacity_result["message"]
            )

            return

        # Η αλλαγή επιτρέπεται,
        # αλλά υπάρχει προειδοποίηση.
        if capacity_result["warning"]:

            self.show_warning_popup(
                capacity_result["message"],
                name,
                people,
                position,
                position_note
            )

            return

        # Κανονική αποθήκευση.
        self.complete_update(
            name,
            people,
            position,
            position_note
        )

    
    def complete_update(
        self,
        name,
        people,
        position,
        position_note
    ):

        if self.is_saving:
            return

        api = getattr(
            self.manager,
            "api_client",
            None
        )

        night = getattr(
            self.manager,
            "current_night",
            None
        )

        if api is None:
            self.message_label.text = "ΑΠΑΙΤΕΙΤΑΙ ΣΥΝΔΕΣΗ"
            return

        if night is None:
            self.message_label.text = "ΔΕΝ ΕΧΕΙ ΕΠΙΛΕΓΕΙ ΒΡΑΔΙΑ"
            return

        if self.reservation_id is None:
            self.message_label.text = "ΔΕΝ ΕΧΕΙ ΕΠΙΛΕΓΕΙ ΚΡΑΤΗΣΗ"
            return

        self.is_saving = True
        self.save_button.disabled = True
        self.message_label.text = "ΑΠΟΘΗΚΕΥΣΗ ΑΛΛΑΓΩΝ..."

        data = {
            "name": name,
            "people": people,
            "position": position,
            "position_note": position_note
        }

        Thread(
            target=self._update_reservation_worker,
            args=(
                api,
                night,
                self.reservation_id,
                data
            ),
            daemon=True
        ).start()


    def _update_reservation_worker(
        self,
        api,
        night,
        reservation_id,
        data
    ):

        try:
            api.update_reservation(
                night.id,
                reservation_id,
                data
            )

        except Exception as error:

            print(
                "UPDATE RESERVATION ERROR:",
                repr(error),
                flush=True
            )

            if isinstance(error, APIError):

                message = str(error)

                if error.status_code == 401:
                    message = "Η ΣΥΝΔΕΣΗ ΕΧΕΙ ΛΗΞΕΙ"

                elif error.status_code == 403:
                    message = "ΔΕΝ ΕΧΕΤΕ ΔΙΚΑΙΩΜΑ ΕΠΕΞΕΡΓΑΣΙΑΣ"

                elif error.status_code == 404:
                    message = "Η ΚΡΑΤΗΣΗ ΔΕΝ ΒΡΕΘΗΚΕ"

                elif error.status_code == 409:
                    message = "Η ΑΛΛΑΓΗ ΔΕΝ ΕΠΙΤΡΕΠΕΤΑΙ"

                elif error.status_code == 0:
                    message = (
                        "ΑΒΕΒΑΙΟ ΑΠΟΤΕΛΕΣΜΑ. "
                        "ΕΛΕΓΞΕ ΤΗΝ ΚΡΑΤΗΣΗ ΠΡΙΝ ΞΑΝΑΔΟΚΙΜΑΣΕΙΣ"
                    )

            else:
                message = (
                    "ΑΒΕΒΑΙΟ ΑΠΟΤΕΛΕΣΜΑ. "
                    "ΕΛΕΓΞΕ ΤΗΝ ΚΡΑΤΗΣΗ ΠΡΙΝ ΞΑΝΑΔΟΚΙΜΑΣΕΙΣ"
                )

            Clock.schedule_once(
                lambda dt, msg=message:
                self._update_failed(msg),
                0
            )

            return

        try:
            ReservationService.load_reservations(
                night,
                api_client=api
            )

        except Exception as error:

            print(
                "UPDATE REFRESH ERROR:",
                repr(error),
                flush=True
            )

            Clock.schedule_once(
                lambda dt:
                self._update_saved_with_warning(),
                0
            )

            return

        Clock.schedule_once(
            lambda dt:
            self._update_saved(),
            0
        )

    def _update_saved(self):

        self.is_saving = False
        self.save_button.disabled = False
        self.message_label.text = ""

        self.manager.current = self.return_screen

    def _update_saved_with_warning(self):

        self.is_saving = False
        self.save_button.disabled = False

        self.message_label.text = (
            "Η ΑΛΛΑΓΗ ΑΠΟΘΗΚΕΥΤΗΚΕ, "
            "ΑΛΛΑ Η ΛΙΣΤΑ ΔΕΝ ΑΝΑΝΕΩΘΗΚΕ"
        )

    def _update_failed(self, message):

        self.is_saving = False
        self.save_button.disabled = False

        self.message_label.text = message


    def show_blocked_popup(
        self,
        message
    ):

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
            title="Η ΑΛΛΑΓΗ ΔΕΝ ΕΠΙΤΡΕΠΕΤΑΙ",
            content=content,
            size_hint=(0.85, 0.5),
            auto_dismiss=False
        )

        ok_button.bind(
            on_press=popup.dismiss
        )

        popup.open()

    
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

        message_label = Label(text=message)

        buttons_layout = BoxLayout(
            orientation="horizontal",
            spacing=10,
            size_hint_y=None,
            height=55
        )

        cancel_button = Button(text="ΑΚΥΡΩΣΗ")
        continue_button = Button(text="ΣΥΝΕΧΕΙΑ")

        buttons_layout.add_widget(cancel_button)
        buttons_layout.add_widget(continue_button)

        content.add_widget(message_label)
        content.add_widget(buttons_layout)

        popup = Popup(
            title="ΠΡΟΕΙΔΟΠΟΙΗΣΗ",
            content=content,
            size_hint=(0.9, 0.55),
            auto_dismiss=False
        )

        cancel_button.bind(on_press=popup.dismiss)

        def continue_update(instance):
            popup.dismiss()

            self.complete_update(
                name,
                people,
                position,
                position_note
            )

        continue_button.bind(
            on_press=continue_update
        )

        popup.open()


        def continue_update(instance):

            popup.dismiss()

            self.complete_update(
                name,
                people,
                position
            )

        continue_button.bind(
            on_press=continue_update
        )

        popup.open()

    def go_back(self, instance):
        self.manager.current = self.return_screen