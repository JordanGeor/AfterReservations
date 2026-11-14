from datetime import datetime, timedelta

from services.night_service import NightService


class HistoryService:

    # Η βραδιά ολοκληρώνεται στις 07:00
    # της επόμενης ημερολογιακής ημέρας.
    NIGHT_END_HOUR = 7

    # Default διατήρηση ιστορικού:
    # 1 εβδομάδα
    retention_days = 7

    RETENTION_OPTIONS = {
        "72 ΩΡΕΣ": 3,
        "1 ΕΒΔΟΜΑΔΑ": 7,
        "15 ΗΜΕΡΕΣ": 15,
        "1 ΜΗΝΑΣ": 30
    }

    @classmethod
    def load_settings(cls):

        settings = SettingsService.get_settings()

        cls.retention_days = settings.get(
            "history_retention_days",
            7
        )

    
    @classmethod
    def load_settings_from_api(cls, api_client):

        settings = api_client.get_settings()

        retention_days = settings.get(
            "history_retention_days",
            7
        )

        if retention_days not in cls.RETENTION_OPTIONS.values():
            raise ValueError(
                "ΜΗ ΕΓΚΥΡΗ ΡΥΘΜΙΣΗ ΔΙΑΤΗΡΗΣΗΣ ΙΣΤΟΡΙΚΟΥ"
            )

        cls.retention_days = retention_days

        return settings

    
    @classmethod
    def set_retention_from_api(cls, api_client, option):

        if option not in cls.RETENTION_OPTIONS:
            raise ValueError(
                "ΜΗ ΕΓΚΥΡΗ ΕΠΙΛΟΓΗ ΔΙΑΤΗΡΗΣΗΣ ΙΣΤΟΡΙΚΟΥ"
            )

        retention_days = cls.RETENTION_OPTIONS[option]

        result = api_client.update_settings({
            "history_retention_days": retention_days
        })

        settings = result["settings"]

        saved_days = settings["history_retention_days"]

        if saved_days != retention_days:
            raise ValueError(
                "Η ΑΠΟΘΗΚΕΥΜΕΝΗ ΡΥΘΜΙΣΗ ΔΕΝ ΣΥΜΦΩΝΕΙ"
            )

        cls.retention_days = saved_days

        return settings

    @classmethod
    def set_retention(cls, option):

        if option not in cls.RETENTION_OPTIONS:
            return False

        cls.retention_days = (
            cls.RETENTION_OPTIONS[option]
        )

        current_settings = (
            SettingsService.get_settings()
        )

        SettingsService.update_settings(
            total_capacity=current_settings.get(
                "total_capacity",
                0
            ),
            warning_percentage=current_settings.get(
                "warning_percentage",
                90
            ),
            hard_limit=current_settings.get(
                "hard_limit",
                False
            ),
            history_retention_days=(
                cls.retention_days
            )
        )

        return True

    @classmethod
    def get_retention_option(cls):

        for option, days in (
            cls.RETENTION_OPTIONS.items()
        ):
            if days == cls.retention_days:
                return option

        return "1 ΕΒΔΟΜΑΔΑ"

    @classmethod
    def get_night_end_datetime(
        cls,
        night
    ):
        """
        Επιστρέφει την πραγματική ώρα λήξης
        μιας βραδιάς.

        Παράδειγμα:
        Βραδιά 26/09/2026
        λήγει 27/09/2026 στις 07:00.
        """

        try:
            night_date = datetime.strptime(
                night.date,
                "%d/%m/%Y"
            )
        except ValueError:
            return None

        night_end = (
            night_date
            + timedelta(days=1)
        ).replace(
            hour=cls.NIGHT_END_HOUR,
            minute=0,
            second=0,
            microsecond=0
        )

        return night_end

    @classmethod
    def is_night_in_history(
        cls,
        night,
        now=None
    ):

        if now is None:
            now = datetime.now()

        night_end = (
            cls.get_night_end_datetime(
                night
            )
        )

        if night_end is None:
            return False

        return now >= night_end

    @classmethod
    def get_history_nights(cls):

        now = datetime.now()

        history_nights = []

        for night in NightService.get_nights():

            if cls.is_night_in_history(
                night,
                now
            ):
                history_nights.append(night)

        return sorted(
            history_nights,
            key=lambda night:
            cls.get_night_end_datetime(night),
            reverse=True
        )

    @classmethod
    def cleanup_old_history(cls):

        now = datetime.now()

        dates_to_delete = []

        for night in NightService.get_nights():

            night_end = (
                cls.get_night_end_datetime(
                    night
                )
            )

            if night_end is None:
                continue

            # Δεν αγγίζουμε ενεργές ή
            # μελλοντικές βραδιές.
            if now < night_end:
                continue

            delete_at = (
                night_end
                + timedelta(
                    days=cls.retention_days
                )
            )

            if now >= delete_at:
                dates_to_delete.append(
                    night.date
                )

        for date in dates_to_delete:
            NightService.delete_night(
                date
            )

        return len(dates_to_delete)
