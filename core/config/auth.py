from pydantic import Field

from core.config._base import CoreBaseSettings

DEFAULT_JWT_SECRET = "fallback-secret-key-for-jwt-signing-change-in-prod"


class AuthSettings(CoreBaseSettings):
    """JWT, OAuth, API key, and dev bypass authentication settings."""

    jwt_secret_key: str = DEFAULT_JWT_SECRET
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = Field(default=15, ge=1)
    jwt_refresh_expire_days: int = Field(default=7, ge=1)
    cookie_domain: str | None = None

    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = "http://localhost:8000/api/v1/auth/google/callback"

    auth_dev_bypass: bool = False
    auth_dev_user_id: int = 1
    auth_dev_role_name: str = "admin"

    third_party_api_keys: str = ""
    quiz_webhook_secret: str = ""

    @property
    def third_party_api_key_list(self) -> list[str]:
        keys = [k.strip() for k in self.third_party_api_keys.split(",") if k.strip()]
        if (
            self.quiz_webhook_secret.strip()
            and self.quiz_webhook_secret.strip() not in keys
        ):
            keys.append(self.quiz_webhook_secret.strip())
        return keys


auth_settings = AuthSettings()
