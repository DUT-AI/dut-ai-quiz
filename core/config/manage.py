from core.config._base import CoreBaseSettings


class ManageSettings(CoreBaseSettings):
    """DUT-AI Manage integration settings."""

    manage_base_url: str = ""
    manage_api_key: str = ""
    quiz_webhook_secret: str = ""


manage_settings = ManageSettings()
