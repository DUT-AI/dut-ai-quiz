from core.config._base import CoreBaseSettings


class AppSettings(CoreBaseSettings):
    """HTTP application, CORS, frontend URL, and general lock settings."""

    cors_origins: str = (
        "http://localhost:3000,https://quiz.dutai.site,"
        "https://lms.dutai.io.vn,https://workspace.dutai.io.vn"
    )
    frontend_url: str = "http://localhost:3000"
    review_lock_ttl_seconds: int = 60
    mcp_allowed_hosts: str = "localhost:*,127.0.0.1:*,[::1]:*,api:*,localhost,127.0.0.1"

    @property
    def cors_origin_list(self) -> list[str]:
        return [
            origin.strip().rstrip("/")
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]


app_settings = AppSettings()
