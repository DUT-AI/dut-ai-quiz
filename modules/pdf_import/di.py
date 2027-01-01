from dishka import Provider, Scope, provide
from redis.asyncio import Redis

from modules.pdf_import.application.services import PDFAIParserService
from modules.pdf_import.application.use_cases import (
    AcquireLockUseCase,
    ApproveQuestionUseCase,
    GetImportStatusUseCase,
    HeartbeatLockUseCase,
    RegenerateSolutionUseCase,
    RejectQuestionUseCase,
    ReviewDraftQuestionsUseCase,
    StartImportUseCase,
    StartPdfImportUseCase,
)
from modules.pdf_import.application.use_cases.document_drafts import (
    QueueDocumentDraftsUseCase,
)
from modules.pdf_import.domain.interfaces import (
    IDraftQuestionReviewRepository,
    IImportSessionRepository,
    IPdfImportQueue,
)
from modules.pdf_import.infrastructure.adapters import ArqPdfImportQueue
from modules.pdf_import.infrastructure.repositories import (
    ImportSessionRepository,
)
from modules.question_bank.infrastructure.repositories.draft_question_review import (
    DraftQuestionReviewRepository,
)


class PdfImportProvider(Provider):
    """Dishka DI provider for PDF Import (API/shared scope; excludes heavy OCR worker libs)."""

    scope = Scope.REQUEST

    import_session_repo = provide(
        ImportSessionRepository, provides=IImportSessionRepository
    )
    draft_question_review_repo = provide(
        DraftQuestionReviewRepository, provides=IDraftQuestionReviewRepository
    )

    @provide(scope=Scope.APP)
    def pdf_import_queue(self, redis: Redis) -> IPdfImportQueue:
        return ArqPdfImportQueue(redis)

    pdf_ai_parser = provide(PDFAIParserService, scope=Scope.APP)

    start_pdf_import_uc = provide(StartPdfImportUseCase)
    start_import_uc = provide(StartImportUseCase)
    get_import_status_uc = provide(GetImportStatusUseCase)
    review_draft_questions_uc = provide(ReviewDraftQuestionsUseCase)
    queue_document_drafts_uc = provide(QueueDocumentDraftsUseCase)
    approve_question_uc = provide(ApproveQuestionUseCase)
    reject_question_uc = provide(RejectQuestionUseCase)
    regenerate_solution_uc = provide(RegenerateSolutionUseCase)
    acquire_lock_uc = provide(AcquireLockUseCase)
    heartbeat_lock_uc = provide(HeartbeatLockUseCase)
