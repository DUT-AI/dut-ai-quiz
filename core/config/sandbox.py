from core.config._base import CoreBaseSettings


class SandboxSettings(CoreBaseSettings):
    """Hackathon execution sandbox settings."""

    sandbox_timeout_seconds: int = 900
    sandbox_mem_limit: str = "4g"
    sandbox_cpu_limit: int = 2000000000
    sandbox_image_name: str = "python:3.12-slim"
    log_max_lines: int = 50


sandbox_settings = SandboxSettings()
