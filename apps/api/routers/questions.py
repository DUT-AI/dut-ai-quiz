from uuid import UUID

from dishka.integrations.fastapi import FromDishka, inject
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from apps.api.deps import CurrentUser, EducatorUser
from apps.api.schemas.lessons import RelatedLessonOut, RelativeDocumentOut
from apps.api.schemas.questions import (
    PaginatedQuestionsOut,
    QuestionAnswerIn,
    QuestionAnswerOut,
    QuestionBulkDeleteIn,
    QuestionBulkDeleteOut,
    QuestionOut,
    QuestionToStudent,
    RelatedQuestionOut,
    RelatedQuestionsIn,
)
from core.ai.interface import EmbeddingServiceError
from core.config import ai_settings
from core.security.auth_types import SystemPermission
from modules.learning.application.use_cases import GetRelatedLessonsUseCase
from modules.pdf_import.application.dtos import DocumentDraftsDTO
from modules.pdf_import.application.use_cases.document_drafts import (
    QueueDocumentDraftsUseCase,
)
from modules.question_bank.application.dtos import (
    QuestionBulkCreateDTO,
    QuestionCreateDTO,
    QuestionListQueryDTO,
    QuestionUpdateDTO,
)
from modules.question_bank.application.use_cases import (
    AiRegenerateSolutionUseCase,
    AnswerQuestionUseCase,
    BulkCreateQuestionsUseCase,
    BulkDeleteQuestionsUseCase,
    CreateQuestionUseCase,
    DeleteQuestionUseCase,
    FindRelatedQuestionsUseCase,
    GetQuestionUseCase,
    HeartbeatQuestionUseCase,
    ListQuestionsUseCase,
    PublishQuestionUseCase,
    UpdateQuestionUseCase,
)
from modules.question_bank.domain.entities import Difficulty, PoolType, QuestionStatus


class AiRegenerateRequest(BaseModel):
    custom_prompt: str | None = None


router = APIRouter(prefix="/questions", tags=["questions"])


def sanitize_questions_for_student(questions: list) -> list:
    return [QuestionToStudent.model_validate(q) for q in questions]


@router.get("", response_model=list[QuestionOut] | PaginatedQuestionsOut)
@inject
async def list_questions_route(
    user: CurrentUser,
    use_case: FromDishka[ListQuestionsUseCase],
    pool_type: PoolType | None = None,
    difficulty: Difficulty | None = None,
    lesson_id: UUID | None = None,
    tag: str | None = None,
    import_session_id: UUID | None = None,
    status: QuestionStatus | None = None,
    related_questions: bool | None = Query(None),
    search: str | None = Query(None),
    page: int | None = Query(None, ge=1),
    page_size: int | None = Query(None, ge=1, le=100),
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=2000),
    paginated: bool = Query(False),
):
    # Calculate offset & limit if page & page_size are supplied
    effective_limit = limit
    effective_offset = offset
    current_page = page or 1
    current_page_size = page_size or limit

    if page is not None and page_size is not None:
        effective_limit = page_size
        effective_offset = (page - 1) * page_size
    elif page_size is not None:
        effective_limit = page_size
    elif page is not None:
        effective_offset = (page - 1) * limit

    # For guests/students, we only allow viewing PUBLIC questions.
    if not user.has_permission(SystemPermission.MANAGE_QUESTION):
        pool_type = PoolType.PRACTICE
        status = QuestionStatus.PUBLIC
    elif status is None:
        status = QuestionStatus.PUBLIC

    q = QuestionListQueryDTO(
        pool_type=pool_type,
        difficulty=difficulty,
        lesson_id=lesson_id,
        tag=tag,
        import_session_id=import_session_id,
        status=status,
        related_questions=related_questions,
        search=search,
        offset=effective_offset,
        limit=effective_limit,
    )
    rows = await use_case.execute(q)
    if not user.has_permission(SystemPermission.MANAGE_QUESTION):
        rows = sanitize_questions_for_student(rows)

    if paginated:
        total = await use_case.count(q)
        total_pages = (
            (total + current_page_size - 1) // current_page_size
            if current_page_size > 0
            else 1
        )
        return PaginatedQuestionsOut(
            items=[QuestionOut.model_validate(r) for r in rows],
            total=total,
            page=current_page,
            page_size=current_page_size,
            total_pages=total_pages,
        )

    return rows


@router.post("", response_model=QuestionOut)
@inject
async def create_question_route(
    user: EducatorUser,
    body: QuestionCreateDTO,
    use_case: FromDishka[CreateQuestionUseCase],
):
    body.created_by = user.id
    return await use_case.execute(body)


@router.post("/document-drafts")
@inject
async def queue_document_drafts(
    user: EducatorUser,
    body: DocumentDraftsDTO,
    use_case: FromDishka[QueueDocumentDraftsUseCase],
) -> dict:
    count = await use_case.execute(body, user.id)
    return {"import_session_id": body.import_session_id, "count": count}


@router.post("/related", response_model=list[RelatedQuestionOut])
@inject
async def find_related_questions_route(
    user: CurrentUser,
    body: RelatedQuestionsIn,
    use_case: FromDishka[FindRelatedQuestionsUseCase],
):
    pool_type = body.pool_type
    if not user.has_permission(SystemPermission.MANAGE_QUESTION):
        pool_type = PoolType.PRACTICE

    try:
        return await use_case.execute(
            content=body.content,
            limit=body.limit,
            min_score=(
                ai_settings.related_question_min_score
                if body.min_score is None
                else body.min_score
            ),
            pool_type=pool_type,
        )
    except EmbeddingServiceError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/{question_id}", response_model=QuestionOut)
@inject
async def get_question_route(
    user: EducatorUser,
    question_id: UUID,
    use_case: FromDishka[GetQuestionUseCase],
):
    q = await use_case.execute(question_id)
    if not q:
        raise HTTPException(status_code=404, detail="Not found")
    return q


@router.patch("/{question_id}", response_model=QuestionOut)
@inject
async def update_question_route(
    user: EducatorUser,
    question_id: UUID,
    body: QuestionUpdateDTO,
    use_case: FromDishka[UpdateQuestionUseCase],
):
    q = await use_case.execute(question_id, body)
    if not q:
        raise HTTPException(status_code=404, detail="Not found")
    return q


@router.delete("/{question_id}")
@inject
async def delete_question_route(
    user: EducatorUser,
    question_id: UUID,
    use_case: FromDishka[DeleteQuestionUseCase],
):
    ok = await use_case.execute(question_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Not found")
    return {"ok": True}


@router.post("/bulk", response_model=list[QuestionOut])
@inject
async def bulk_create_questions_route(
    user: EducatorUser,
    body: QuestionBulkCreateDTO,
    use_case: FromDishka[BulkCreateQuestionsUseCase],
):
    body.created_by = user.id
    return await use_case.execute(body)


@router.post("/bulk-delete", response_model=QuestionBulkDeleteOut)
@inject
async def bulk_delete_questions_route(
    user: EducatorUser,
    body: QuestionBulkDeleteIn,
    use_case: FromDishka[BulkDeleteQuestionsUseCase],
):
    count = await use_case.execute(body.question_ids)
    return QuestionBulkDeleteOut(deleted_count=count)


@router.post("/{question_id}/answer", response_model=QuestionAnswerOut)
@inject
async def answer_question_route(
    user: CurrentUser,
    question_id: UUID,
    body: QuestionAnswerIn,
    use_case: FromDishka[AnswerQuestionUseCase],
):
    result = await use_case.execute(question_id, body.option_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Question not found")
    return result


@router.get("/{question_id}/related-lessons", response_model=list[RelatedLessonOut])
@inject
async def get_related_lessons_route(
    user: CurrentUser,
    question_id: UUID,
    use_case: FromDishka[GetRelatedLessonsUseCase],
    limit: int = Query(3, ge=1, le=10),
    min_score: float | None = Query(None, ge=-1, le=1),
):
    try:
        result = await use_case.execute(
            question_id,
            limit=limit,
            min_score=(
                ai_settings.related_lesson_min_score if min_score is None else min_score
            ),
        )
    except EmbeddingServiceError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if result is None:
        raise HTTPException(status_code=404, detail="Question not found")
    return result


@router.get(
    "/{question_id}/relative-documents", response_model=list[RelativeDocumentOut]
)
@inject
async def get_relative_document(
    user: CurrentUser,
    question_id: UUID,
    use_case: FromDishka[GetRelatedLessonsUseCase],
    limit: int = Query(3, ge=1, le=10),
    min_score: float | None = Query(None, ge=-1, le=1),
):
    try:
        result = await use_case.get_relative_document(
            question_id,
            limit=limit,
            min_score=(
                ai_settings.related_lesson_min_score if min_score is None else min_score
            ),
        )
    except EmbeddingServiceError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if result is None:
        raise HTTPException(status_code=404, detail="Question not found")
    return result


@router.post("/{question_id}/heartbeat")
@inject
async def heartbeat_question_route(
    user: EducatorUser,
    question_id: UUID,
    use_case: FromDishka[HeartbeatQuestionUseCase],
):
    ok = await use_case.execute(question_id, user.id)
    if not ok:
        raise HTTPException(
            status_code=409,
            detail="Could not acquire lock or question not found/not draft.",
        )
    return {"ok": True}


@router.post("/{question_id}/ai-regenerate", response_model=QuestionOut)
@inject
async def ai_regenerate_route(
    user: EducatorUser,
    question_id: UUID,
    body: AiRegenerateRequest,
    use_case: FromDishka[AiRegenerateSolutionUseCase],
):
    # Depending on requirements, we can also check the lock here before allowing regenerate.
    q = await use_case.execute(question_id, body.custom_prompt)
    if not q:
        raise HTTPException(status_code=404, detail="Not found or not draft")
    return q


@router.put("/{question_id}/publish", response_model=QuestionOut)
@inject
async def publish_question_route(
    user: EducatorUser,
    question_id: UUID,
    use_case: FromDishka[PublishQuestionUseCase],
):
    try:
        q = await use_case.execute(question_id, user.id)
        if not q:
            raise HTTPException(status_code=404, detail="Not found or not draft")
        return q
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e)) from e
