from core.config._base import CoreBaseSettings


class PdfSettings(CoreBaseSettings):
    """PDF import parsing and lesson PDF export settings."""

    pdf_max_size_mb: int = 20
    pdf_image_min_px: int = 80
    kroki_api_url: str = ""
    kroki_timeout_seconds: float = 15.0


pdf_settings = PdfSettings()
