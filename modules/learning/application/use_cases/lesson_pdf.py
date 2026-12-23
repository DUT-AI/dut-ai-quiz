from modules.learning.application.ports import ILessonPdfRenderer
from modules.learning.domain.interfaces import ILessonRepository


class ExportLessonPdfUseCase:
    """Build a downloadable PDF from a lesson's saved Markdown content."""

    def __init__(
        self, lesson_repo: ILessonRepository, pdf_renderer: ILessonPdfRenderer
    ) -> None:
        self._lesson_repo = lesson_repo
        self._pdf_renderer = pdf_renderer

    async def execute(self, slug: str) -> bytes | None:
        lesson = await self._lesson_repo.get_by_slug(slug)
        if not lesson:
            return None
        return await self._pdf_renderer.render(lesson.name, lesson.content_md or "")
