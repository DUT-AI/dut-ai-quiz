from typing import Protocol


class ILessonPdfRenderer(Protocol):
    async def render(self, title: str, content_md: str) -> bytes: ...


class LessonPdfAssetError(ValueError):
    """Lesson content includes an asset that cannot be rendered in a PDF."""
