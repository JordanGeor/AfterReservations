from kivy.graphics import Color, RoundedRectangle
from kivy.graphics import Color, Rectangle, RoundedRectangle
from kivy.metrics import dp
from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from widgets.hover_button import HoverButton as Button
from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup
from kivy.clock import Clock
from threading import Thread
from services.api_client import APIError

from widgets.uppercase_input import UppercaseTextInput
from services.reservation_service import ReservationService
from services.night_service import NightService
from models.reservation import Reservation


class ReservationsScreen(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.reservation_service = ReservationService()
        self.return_screen = "staff"
        self.mode = "view"
        self.is_cancelling = False

        # Automatic API refresh
        self.refresh_event = None
        self.is_refreshing = False
        self.refresh_interval = 5

        # Unified dark theme
        with self.canvas.before:
            Color(0.035, 0.035, 0.035, 1)
            self.background = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._update_background, size=self._update_background)

        main_layout = BoxLayout(
            orientation="vertical",
            padding=[dp(16), dp(20), dp(16), dp(16)],
            spacing=dp(12)
        )

        club_label = Label(
            text="AFTER SUMMER CLUB",
            font_size=dp(12),
            color=(0.65, 0.65, 0.65, 1),
            size_hint_y=None, height=dp(24),
            halign="left", valign="middle"
        )
        club_label.bind(size=self._fit_label_text)
        main_layout.add_widget(club_label)

        self.title_label = Label(
            text="ΚΡΑΤΗΣΕΙΣ",
            font_size=dp(28), bold=True,
            color=(1, 1, 1, 1),
            size_hint_y=None, height=dp(46),
            halign="left", valign="middle"
        )
        self.title_label.bind(size=self._fit_label_text)
        main_layout.add_widget(self.title_label)

        self.search_input = UppercaseTextInput(
            hint_text="ΑΝΑΖΗΤΗΣΗ ΟΝΟΜΑΤΟΣ",
            multiline=False,
            size_hint_y=None, height=dp(52),
            font_size=dp(16),
            foreground_color=(1, 1, 1, 1),
            hint_text_color=(0.62, 0.62, 0.64, 1),
            background_normal="",
            background_active="",
            background_color=(0, 0, 0, 0),
            cursor_color=(1, 1, 1, 1),
            padding=[dp(14), dp(14), dp(14), dp(8)]
        )
        self.search_input.bind(text=self.on_search)

        search_container = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            height=dp(52)
        )

        with search_container.canvas.before:
            Color(0.16, 0.16, 0.18, 1)
            search_background = RoundedRectangle(
                pos=search_container.pos,
                size=search_container.size,
                radius=[dp(12)]
            )

        search_container.bind(
            pos=lambda widget, value: setattr(
                search_background, "pos", value
            ),
            size=lambda widget, value: setattr(
                search_background, "size", value
            )
        )

        self.search_input.size_hint_y = 1
        search_container.add_widget(self.search_input)
        main_layout.add_widget(search_container)

        self.info_label = Label(
            text="", font_size=dp(13),
            color=(0.7, 0.7, 0.7, 1),
            size_hint_y=None, height=dp(34),
            halign="left", valign="middle"
        )
        self.info_label.bind(size=self._fit_label_text)
        main_layout.add_widget(self.info_label)

        scroll = ScrollView(do_scroll_x=False, bar_width=dp(4))
        self.reservations_layout = BoxLayout(
            orientation="vertical",
            spacing=dp(9),
            size_hint_y=None,
            padding=[0, dp(3), 0, dp(10)]
        )
        self.reservations_layout.bind(
            minimum_height=self.reservations_layout.setter("height")
        )
        scroll.add_widget(self.reservations_layout)
        main_layout.add_widget(scroll)

        back_button = Button(
            text="ΠΙΣΩ", font_size=dp(16), bold=True,
            color=(1, 1, 1, 1),
            size_hint_y=None, height=dp(54),
            background_normal="", background_down="",
            background_color=(0, 0, 0, 0)
        )
        with back_button.canvas.before:
            Color(0.17, 0.17, 0.19, 1)
            back_background = RoundedRectangle(
                pos=back_button.pos, size=back_button.size,
                radius=[dp(12)]
            )
        back_button.bind(
            pos=lambda widget, value: setattr(back_background, "pos", value),
            size=lambda widget, value: setattr(back_background, "size", value)
        )
        back_button.bind(on_press=self.go_back)
        main_layout.add_widget(back_button)
        self.add_widget(main_layout)

    @staticmethod
    def _fit_label_text(label, size):
        label.text_size = size

    def _update_background(self, *args):
        self.background.pos = self.pos
        self.background.size = self.size

    def on_pre_enter(self, *args):

        mode_titles = {
            "view": "ΚΡΑΤΗΣΕΙΣ",
            "edit": "ΕΠΕΞΕΡΓΑΣΙΑ ΚΡΑΤΗΣΕΩΝ",
            "cancel": "ΑΚΥΡΩΣΗ ΚΡΑΤΗΣΕΩΝ",
            "check": "CHECK ΚΡΑΤΗΣΕΩΝ",
            "history": "ΙΣΤΟΡΙΚΟ ΚΡΑΤΗΣΕΩΝ"
        }
        self.title_label.text = mode_titles.get(self.mode, "ΚΡΑΤΗΣΕΙΣ")
        self.search_input.text = ""

        if self.mode != "history":

            night = getattr(
                self.manager,
                "current_night",
                None
            )

            if night is not None:

                refreshed_night = NightService.get_night(
                    night.date
                )

                if refreshed_night is not None:
                    self.manager.current_night = refreshed_night

        self.refresh_reservations()

        if self.mode != "history":
            self.refresh_reservations_from_api()
            self.start_auto_refresh()


    def start_auto_refresh(self):

        self.stop_auto_refresh()

        if self.mode == "history":
            return

        self.refresh_event = Clock.schedule_interval(
            self._auto_refresh_callback,
            self.refresh_interval
        )


    def _auto_refresh_callback(self, dt):

        if self.mode == "history":
            return

        if self.manager is None:
            return

        self.refresh_reservations_from_api()
    

    
    def refresh_reservations_from_api(self):

        if self.is_refreshing:
            return

        api = getattr(self.manager, "api_client", None)
        night = getattr(self.manager, "current_night", None)

        if api is None or night is None:
            return

        self.is_refreshing = True

        try:
            Thread(
                target=self._refresh_reservations_worker,
                args=(api, night),
                daemon=True
            ).start()

        except Exception as error:
            self.is_refreshing = False
            print(
                "RESERVATIONS THREAD ERROR:",
                repr(error),
                flush=True
            )


    def _refresh_reservations_worker(self, api, night):

        try:
            response = api.get_reservations(night.id)

            Clock.schedule_once(
                lambda dt: self._apply_api_reservations(
                    night, response
                ),
                0
            )

        except Exception as error:
            print(
                "RESERVATIONS API REFRESH ERROR:",
                repr(error),
                flush=True
            )

        finally:
            Clock.schedule_once(
                lambda dt: setattr(
                    self,
                    "is_refreshing",
                    False
                ),
                0
            )

    def _apply_api_reservations(self, night, response):
        if self.manager.current_night is not night:
            return

        reservations = []

        for item in response.get("reservations", []):
            data = item.get("data", {})

            reservations.append(
                Reservation(
                    name=data.get("name", ""),
                    people=data.get("people", 0),
                    position=data.get("position", ""),
                    arrived_people=data.get("arrived_people", 0),
                    reservation_id=item.get("id"),
                    position_id=data.get("position_id"),
                    position_note=data.get("position_note", "")
                )
            )

        night.reservations = reservations
        self.refresh_reservations()

    
    def stop_auto_refresh(self):

        if self.refresh_event is not None:
            self.refresh_event.cancel()
            self.refresh_event = None


    def on_leave(self, *args):

        self.stop_auto_refresh()


    def on_search(self, instance, value):
        self.refresh_reservations()

    def refresh_reservations(self):
        self.reservations_layout.clear_widgets()

        if self.mode == "history":
            night = getattr(
                self.manager,
                "history_night",
                None
            )
        else:
            night = getattr(
                self.manager,
                "current_night",
                None
            )

        if night is None:
            self.info_label.text = (
                "ΔΕΝ ΕΧΕΙ ΕΠΙΛΕΓΕΙ ΒΡΑΔΙΑ"
            )
            return

        if self.mode == "history":
            reservations = sorted(
                night.reservations,
                key=lambda reservation:
                reservation.name
            )
        else:
            reservations = sorted(
                night.reservations,
                key=lambda reservation: reservation.name
            )

        search_text = self.search_input.text.strip()

        if search_text:
            reservations = [
                reservation
                for reservation in reservations
                if search_text in reservation.name
            ]

        self.info_label.text = (
            f"{len(reservations)} ΚΡΑΤΗΣΕΙΣ"
        )

        if not reservations:
            self.reservations_layout.add_widget(
                Label(
                    text="ΔΕΝ ΥΠΑΡΧΟΥΝ ΚΡΑΤΗΣΕΙΣ",
                    size_hint_y=None,
                    height=60
                )
            )
            return

        
        for reservation in reservations:

            position_note = getattr(
                reservation,
                "position_note",
                ""
            )

            button_text = (
                f"{reservation.name}\n"
                f"{reservation.position} • "
                f"{reservation.people} ΑΤΟΜΑ • "
                f"CHECK "
                f"{reservation.arrived_people}/"
                f"{reservation.people}"
            )

            if position_note:
                button_text += (
                    f"\nΣΗΜΕΙΩΣΗ: {position_note}"
                )

            button = Button(
                text=button_text,
                font_size=dp(15),
                bold=False,
                color=(1, 1, 1, 1),
                halign="left", valign="middle",
                size_hint_y=None,
                height=dp(116) if position_note else dp(90),
                background_normal="", background_down="",
                background_color=(0, 0, 0, 0)
            )
            button.bind(
                size=lambda widget, size: setattr(
                    widget, "text_size", (max(0, size[0] - dp(30)), size[1])
                )
            )
            with button.canvas.before:
                Color(0.14, 0.14, 0.16, 1)
                card_background = RoundedRectangle(
                    pos=button.pos, size=button.size,
                    radius=[dp(12)]
                )
            button.bind(
                pos=lambda widget, value, bg=card_background: setattr(bg, "pos", value),
                size=lambda widget, value, bg=card_background: setattr(bg, "size", value)
            )
            button.bind(
                on_press=lambda instance,
                reservation_id=reservation.id:
                self.reservation_pressed(reservation_id)
            )
            self.reservations_layout.add_widget(button)

    def reservation_pressed(self, reservation_id):

        if self.mode in ("view", "history"):
            return

        if self.mode == "edit":
            edit_screen = self.manager.get_screen(
                "edit_reservation"
            )

            edit_screen.return_screen = "reservations"
            edit_screen.load_reservation(
                reservation_id
            )

            self.manager.current = "edit_reservation"

        if self.mode == "cancel":
            self.show_cancel_confirmation(
                reservation_id
            )

        if self.mode == "check":
            check_screen = self.manager.get_screen(
                "check"
            )

            check_screen.return_screen = "reservations"
            check_screen.load_reservation(
                reservation_id
            )

            self.manager.current = "check"


    def show_cancel_confirmation(self, reservation_id):

        reservation = self.reservation_service.get_reservation(
            self.manager,
            reservation_id
        )

        if reservation is None:
            return

        from kivy.graphics import Color, RoundedRectangle

        layout = BoxLayout(
            orientation="vertical",
            padding=dp(20),
            spacing=dp(18)
        )

        with layout.canvas.before:
            Color(0.10, 0.10, 0.12, 1)
            background = RoundedRectangle(
                pos=layout.pos,
                size=layout.size,
                radius=[dp(16)]
            )

        layout.bind(
            pos=lambda instance, value:
                setattr(background, "pos", value),
            size=lambda instance, value:
                setattr(background, "size", value)
        )

        message = Label(
            text=(
                f"ΑΚΥΡΩΣΗ ΚΡΑΤΗΣΗΣ;\n\n"
                f"{reservation.name}\n"
                f"{reservation.position} • "
                f"{reservation.people} ΑΤΟΜΑ"
            ),
            font_size=dp(16),
            bold=True,
            color=(1, 1, 1, 1),
            halign="center",
            valign="middle"
        )

        message.bind(
            size=lambda instance, value:
                setattr(instance, "text_size", value)
        )

        buttons_layout = BoxLayout(
            spacing=dp(12),
            size_hint_y=None,
            height=dp(54)
        )

        def make_button(text, fill):

            button = Button(
                text=text,
                font_size=dp(14),
                bold=True,
                color=(1, 1, 1, 1),
                background_normal="",
                background_down="",
                background_color=(0, 0, 0, 0)
            )

            with button.canvas.before:
                fill_color = Color(*fill)
                shape = RoundedRectangle(
                    pos=button.pos,
                    size=button.size,
                    radius=[dp(12)]
                )

            button.bind(
                pos=lambda instance, value:
                    setattr(shape, "pos", value),
                size=lambda instance, value:
                    setattr(shape, "size", value)
            )

            def update_state(instance, state):
                if state == "down":
                    fill_color.rgba = (
                        fill[0] * 0.65,
                        fill[1] * 0.65,
                        fill[2] * 0.65,
                        fill[3]
                    )
                else:
                    fill_color.rgba = fill

            button.bind(state=update_state)

            return button

        no_button = make_button(
            "ΟΧΙ",
            (0.25, 0.25, 0.28, 1)
        )

        yes_button = make_button(
            "ΝΑΙ",
            (0.55, 0.16, 0.18, 1)
        )

        buttons_layout.add_widget(no_button)
        buttons_layout.add_widget(yes_button)

        layout.add_widget(message)
        layout.add_widget(buttons_layout)

        popup = Popup(
            title="",
            separator_height=0,
            content=layout,
            size_hint=(0.88, None),
            height=dp(260),
            auto_dismiss=False,
            background="",
            background_color=(0, 0, 0, 0)
        )

        no_button.bind(
            on_press=popup.dismiss
        )

        yes_button.bind(
            on_press=lambda instance:
            self.confirm_cancel(
                reservation_id,
                popup
            )
        )

        popup.open()

    
    def confirm_cancel(self, reservation_id, popup):

        if self.is_cancelling:
            return

        api = getattr(self.manager, "api_client", None)
        night = getattr(self.manager, "current_night", None)

        if api is None or night is None:
            popup.dismiss()
            self.info_label.text = (
                "ΑΠΑΙΤΕΙΤΑΙ ΣΥΝΔΕΣΗ ΚΑΙ ΕΠΙΛΟΓΗ ΒΡΑΔΙΑΣ"
            )
            return

        self.is_cancelling = True
        popup.dismiss()
        self.info_label.text = "ΑΚΥΡΩΣΗ ΚΡΑΤΗΣΗΣ..."

        Thread(
            target=self._cancel_reservation_worker,
            args=(api, night, reservation_id),
            daemon=True
        ).start()


    def _cancel_reservation_worker(
        self,
        api,
        night,
        reservation_id
    ):

        try:
            api.cancel_reservation(
                night.id,
                reservation_id
            )

        except Exception as error:
            print(
                "CANCEL RESERVATION ERROR:",
                repr(error),
                flush=True
            )

            if isinstance(error, APIError):
                message = str(error)

                if error.status_code == 401:
                    message = "Η ΣΥΝΔΕΣΗ ΕΧΕΙ ΛΗΞΕΙ"
                elif error.status_code == 403:
                    message = "ΔΕΝ ΕΧΕΤΕ ΔΙΚΑΙΩΜΑ ΑΚΥΡΩΣΗΣ"
                elif error.status_code == 404:
                    message = "Η ΚΡΑΤΗΣΗ ΔΕΝ ΒΡΕΘΗΚΕ"
                elif error.status_code == 0:
                    message = (
                        "ΑΒΕΒΑΙΟ ΑΠΟΤΕΛΕΣΜΑ. "
                        "ΕΛΕΓΞΕ ΤΗ ΛΙΣΤΑ ΠΡΙΝ ΞΑΝΑΔΟΚΙΜΑΣΕΙΣ"
                    )
            else:
                message = (
                    "ΑΒΕΒΑΙΟ ΑΠΟΤΕΛΕΣΜΑ. "
                    "ΕΛΕΓΞΕ ΤΗ ΛΙΣΤΑ ΠΡΙΝ ΞΑΝΑΔΟΚΙΜΑΣΕΙΣ"
                )

            Clock.schedule_once(
                lambda dt, msg=message:
                self._cancel_failed(msg),
                0
            )
            return

        try:
            response = api.get_reservations(night.id)

            reservations = response.get("reservations", [])

            # Επαναφόρτωση των μοντέλων από το API.
            # Η εφαρμογή χρησιμοποιεί την υπάρχουσα
            # μέθοδο μετατροπής δεδομένων.
            ReservationService.load_reservations(
                night,
                api_client=api
            )

        except Exception as error:
            print(
                "CANCEL REFRESH ERROR:",
                repr(error),
                flush=True
            )

            Clock.schedule_once(
                lambda dt:
                self._cancel_saved_with_warning(),
                0
            )
            return

        Clock.schedule_once(
            lambda dt:
            self._cancel_saved(),
            0
        )

    def _cancel_saved(self):

        self.is_cancelling = False
        self.refresh_reservations()

    def _cancel_saved_with_warning(self):

        self.is_cancelling = False
        self.refresh_reservations()
        self.info_label.text = (
            "Η ΚΡΑΤΗΣΗ ΑΚΥΡΩΘΗΚΕ, "
            "ΑΛΛΑ Η ΛΙΣΤΑ ΔΕΝ ΑΝΑΝΕΩΘΗΚΕ"
        )

    def _cancel_failed(self, message):

        self.is_cancelling = False
        self.info_label.text = message


    def go_back(self, instance):
        self.manager.current = self.return_screen
