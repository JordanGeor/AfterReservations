


class CapacityService:

    total_capacity = 0
    warning_percentage = 90
    hard_limit = False

    @classmethod
    def load_settings(cls):
        settings = SettingsService.get_settings()

        cls.total_capacity = settings.get(
            "total_capacity",
            0
        )

        cls.warning_percentage = settings.get(
            "warning_percentage",
            90
        )

        cls.hard_limit = settings.get(
            "hard_limit",
            False
        )

    @classmethod
    def update_settings(
        cls,
        total_capacity,
        warning_percentage,
        hard_limit
    ):
        cls.total_capacity = total_capacity
        cls.warning_percentage = warning_percentage
        cls.hard_limit = hard_limit

        current_settings = (
            SettingsService.get_settings()
        )

        SettingsService.update_settings(
            total_capacity=total_capacity,
            warning_percentage=warning_percentage,
            hard_limit=hard_limit,
            history_retention_days=(
                current_settings.get(
                    "history_retention_days",
                    7
                )
            )
        )

    
    @classmethod
    def load_settings_from_api(cls, api_client):
        settings = api_client.get_settings()

        cls.total_capacity = settings.get(
            "total_capacity", 0
        )

        cls.warning_percentage = settings.get(
            "warning_percentage", 90
        )

        cls.hard_limit = settings.get(
            "hard_limit", False
        )

        return settings

    
    @classmethod
    def update_settings_from_api(
        cls,
        api_client,
        total_capacity,
        warning_percentage,
        hard_limit
    ):
        data = {
            "total_capacity": total_capacity,
            "warning_percentage": warning_percentage,
            "hard_limit": hard_limit
        }

        result = api_client.update_settings(data)

        settings = result["settings"]

        cls.total_capacity = settings["total_capacity"]
        cls.warning_percentage = settings["warning_percentage"]
        cls.hard_limit = settings["hard_limit"]

        return settings


