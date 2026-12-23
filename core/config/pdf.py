from core.config._base import CoreBaseSettings


class PdfSettings(CoreBaseSettings):
    """PDF import parsing settings."""

    pdf_max_size_mb: int = 20
    pdf_image_min_px: int = 80


pdf_settings = PdfSettings()
