from sqlalchemy.ext.asyncio import AsyncSession

from modules.pdf_import.application.use_cases import ProcessPdfImportUseCase
from modules.pdf_import.infrastructure.adapters.ai_pdf_parser import (
    AIPdfParserStrategy,
)
from modules.pdf_import.infrastructure.repositories import ImportSessionRepository
from modules.question_bank.infrastructure.repositories import QuestionRepository


def build_process_pdf_import_use_case(session: AsyncSession) -> ProcessPdfImportUseCase:
    """Build worker-only ProcessPdfImportUseCase (imports opendataloader/PIL lazily)."""
    return ProcessPdfImportUseCase(
        import_session_repo=ImportSessionRepository(session),
        question_repo=QuestionRepository(session),
        pdf_parser=AIPdfParserStrategy(),
    )
