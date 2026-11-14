from kivy.app import App
from kivy.uix.screenmanager import ScreenManager

from screens.login_screen import LoginScreen
from screens.admin_screen import AdminScreen
from screens.staff_screen import StaffScreen
from screens.reception_screen import ReceptionScreen
from screens.add_reservation_screen import AddReservationScreen
from screens.edit_reservation_screen import EditReservationScreen
from screens.check_screen import CheckScreen
from screens.new_night_screen import NewNightScreen
from screens.select_night_screen import SelectNightScreen
from screens.reservations_screen import ReservationsScreen
from screens.users_screen import UsersScreen
from screens.add_user_screen import AddUserScreen
from screens.edit_user_screen import EditUserScreen
from screens.capacity_screen import CapacityScreen
from screens.positions_screen import PositionsScreen
from screens.add_position_screen import AddPositionScreen
from screens.edit_position_screen import EditPositionScreen
from screens.history_screen import HistoryScreen
from services.capacity_service import CapacityService
from services.history_service import HistoryService
from services.position_service import PositionService
from services.night_service import NightService

class AfterReservationsApp(App):

    def build(self):

        # Οι βραδιές φορτώνονται μετά το Login,
        # μέσω του FastAPI.

        screen_manager = ScreenManager()

        screen_manager.add_widget(
            LoginScreen(name="login")
        )

        screen_manager.add_widget(
            AdminScreen(name="admin")
        )

        screen_manager.add_widget(
            StaffScreen(name="staff")
        )

        screen_manager.add_widget(
            ReceptionScreen(name="reception")
        )

        screen_manager.add_widget(
            AddReservationScreen(
                name="add_reservation"
            )
        )

        screen_manager.add_widget(
            NewNightScreen(name="new_night")
        )

        screen_manager.add_widget(
            SelectNightScreen(name="select_night")
        )

        screen_manager.add_widget(
            ReservationsScreen(name="reservations")
        )

        screen_manager.add_widget(
            EditReservationScreen(
                name="edit_reservation"
            )
        )

        screen_manager.add_widget(
            CheckScreen(name="check")
        )

        screen_manager.add_widget(
            UsersScreen(name="users")
        )

        screen_manager.add_widget(
            AddUserScreen(name="add_user")
        )

        screen_manager.add_widget(
            EditUserScreen(name="edit_user")
        )

        screen_manager.add_widget(
            CapacityScreen(name="capacity")
        )

        screen_manager.add_widget(
            PositionsScreen(name="positions")
        )

        screen_manager.add_widget(
            AddPositionScreen(name="add_position")
        )

        screen_manager.add_widget(
            EditPositionScreen(name="edit_position")
        )

        screen_manager.add_widget(
            HistoryScreen(name="history")
        )

        screen_manager.current_user = None
        screen_manager.current_night = None
        screen_manager.history_night = None

        return screen_manager


if __name__ == "__main__":
    AfterReservationsApp().run()