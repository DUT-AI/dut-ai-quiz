from core.config._base import CoreBaseSettings


class PdfSettings(CoreBaseSettings):
    """PDF import parsing and asset storage settings."""

    pdf_max_size_mb: int = 20
    pdf_image_min_px: int = 80
    pdf_upload_bucket: str = "lms-dev"
    pdf_images_prefix: str = "uploads/pdf-images"


pdf_settings = PdfSettings()
