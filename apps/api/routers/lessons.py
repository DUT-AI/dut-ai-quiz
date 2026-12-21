from uuid import UUID
from urllib.parse import quote

from dishka.integrations.fastapi import FromDishka, inject
from fastapi import APIRouter, File, Form, HTTPException, Query, Response, UploadFile

from apps.api.deps import CurrentUser, EducatorUser, ManageService
from apps.api.schemas.lessons import (
    LessonBulkIndexOut,
    LessonDetailOut,
    LessonEssayQuestionBatchSync,
    LessonEssayQuestionOut,
    LessonIndexOut,
    LessonMetadataOut,
    LessonOut,
    LessonVideoBatchSync,
    LessonVideoOut,
)
from apps.api.schemas.questions import (
    QuestionOut,
    QuestionToStudent,
)
from core.ai.interface import EmbeddingServiceError
from core.security.auth_types import SystemPermission
from modules.homework.application.dtos.homework import LessonExercisesMetadataOutDTO
from modules.learning.application.dtos import (
    LessonCreateDTO,
    LessonDeleteAction,
    LessonReorderDTO,
    LessonUpdateDTO,
)
from modules.learning.application.ports import LessonPdfAssetError
from modules.learning.application.use_cases import (
    CreateLessonUseCase,
    DeleteLessonUseCase,
    ExportLessonPdfUseCase,
    GetLessonBySlugUseCase,
    GetLessonDetailUseCase,
    GetLessonExercisesUseCase,
    GetLessonMetadataUseCase,
    ImportNotionLessonUseCase,
    IndexAllLessonsUseCase,
    IndexLessonUseCase,
    ListLessonEssayQuestionsUseCase,
    ListLessonsUseCase,
    ReorderLessonsUseCase,
    SyncLessonEssayQuestionsUseCase,
    SyncLessonVideosUseCase,
    UpdateLessonUseCase,
)
from modules.learning.domain.interfaces import ILessonVideoRepository
from modules.question_bank.application.dtos import QuestionListQueryDTO
from modules.question_bank.application.use_cases import ListQuestionsUseCase
from modules.question_bank.domain.entities import Difficulty, PoolType

router = APIRouter(prefix="/lessons", tags=["lessons"])


@router.get("", response_model=list[LessonOut])
@inject
async def list_lessons(
    user: CurrentUser,
    use_case: FromDishka[ListLessonsUseCase],
):
    return await use_case.execute()


@router.get("/by-slug/{slug}", response_model=LessonDetailOut)
@inject
async def get_lesson_by_slug(
    slug: str,
    user: CurrentUser,
    use_case: FromDishka[GetLessonBySlugUseCase],
):
    """
    Get lesson by slug.
    Requires authentication via Bearer Token, Cookie, or Third-party API Key (X-API-Key / ?api_key=).
    """
    res = await use_case.execute(slug)
    if not res:
        raise HTTPException(status_code=404, detail="Lesson not found")
    return res


@router.get("/by-slug/{slug}/pdf")
@inject
async def export_lesson_pdf(
    slug: str,
    user: CurrentUser,
    use_case: FromDishka[ExportLessonPdfUseCase],
):
    try:
        pdf_bytes = await use_case.execute(slug)
    except LessonPdfAssetError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if pdf_bytes is None:
        raise HTTPException(status_code=404, detail="Lesson not found")

    filename = f"{slug}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": (
                f"attachment; filename=lesson.pdf; filename*=UTF-8''{quote(filename)}"
            )
        },
    )


@router.get("/{lesson_id}/questions", response_model=list[QuestionOut])
@inject
async def list_lesson_questions(
    lesson_id: UUID,
    user: CurrentUser,
    use_case: FromDishka[ListQuestionsUseCase],
    pool_type: PoolType | None = None,
    difficulty: Difficulty | None = None,
    tag: str | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
):
    # Learners and third-parties only see practice questions. Educators/Admins can filter both PRACTICE and EXAM.
    is_teacher = user.has_permission(SystemPermission.MANAGE_LESSON)
    if not is_teacher:
        pool_type = PoolType.PRACTICE

    query = QuestionListQueryDTO(
        pool_type=pool_type,
        difficulty=difficulty,
        lesson_id=lesson_id,
        tag=tag,
        offset=offset,
        limit=limit,
    )
    rows = await use_case.execute(query)
    if not is_teacher:
        rows = [QuestionToStudent.model_validate(q) for q in rows]
    return rows


@router.get("/{lesson_id}", response_model=LessonDetailOut)
@inject
async def get_lesson(
    lesson_id: str,
    user: CurrentUser,
    use_case: FromDishka[GetLessonDetailUseCase],
):
    is_teacher = user.has_permission(SystemPermission.MANAGE_LESSON)
    res = await use_case.execute(lesson_id, is_teacher=is_teacher)
    if not res:
        raise HTTPException(status_code=404, detail="Lesson not found")
    if not is_teacher:
        import copy

        res = copy.deepcopy(res)
        res["questions"] = [
            QuestionToStudent.model_validate(q) for q in res.get("questions", [])
        ]
    return res


@router.post("", response_model=LessonOut)
@inject
async def create_lesson(
    user: EducatorUser,
    body: LessonCreateDTO,
    use_case: FromDishka[CreateLessonUseCase],
):
    return await use_case.execute(body)


@router.post("/import-notion", response_model=LessonOut)
@inject
async def import_notion_lesson(
    user: EducatorUser,
    use_case: FromDishka[ImportNotionLessonUseCase],
    file: UploadFile = File(
        ..., description="ZIP file exported from Notion containing markdown and images"
    ),
    module_id: str | None = Form(None),
    name: str | None = Form(None),
    description: str | None = Form(None),
    lesson_id: str | None = Form(None),
):
    """
    Import a lesson from a ZIP file containing Markdown and images exported from Notion.
    Educator or Admin only.
    """
    if file.filename and not file.filename.endswith(".zip"):
        raise HTTPException(
            status_code=400, detail="Only ZIP files (.zip) are supported"
        )

    mid = None
    if (
        module_id
        and module_id.strip()
        and module_id.strip().lower() not in ("null", "undefined", "none", "string")
    ):
        try:
            mid = UUID(module_id.strip())
        except ValueError as e:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid module_id UUID format: {module_id}",
            ) from e

    lid = None
    if (
        lesson_id
        and lesson_id.strip()
        and lesson_id.strip().lower() not in ("null", "undefined", "none", "string")
    ):
        try:
            lid = UUID(lesson_id.strip())
        except ValueError as e:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid lesson_id UUID format: {lesson_id}",
            ) from e

    try:
        zip_bytes = await file.read()
        res = await use_case.execute(
            zip_bytes=zip_bytes,
            module_id=mid,
            custom_name=name,
            custom_description=description,
            lesson_id=lid,
        )
        return res
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to import lesson: {str(e)}"
        ) from e


@router.post("/reorder")
@inject
async def reorder_lessons(
    user: EducatorUser,
    body: LessonReorderDTO,
    use_case: FromDishka[ReorderLessonsUseCase],
):
    """Reorder lessons in the system. Educator or Admin only."""
    await use_case.execute(body)
    return {"ok": True}


@router.post("/embeddings/reindex-all", response_model=LessonBulkIndexOut)
@inject
async def reindex_all_lessons(
    user: EducatorUser,
    use_case: FromDishka[IndexAllLessonsUseCase],
):
    """Reindex embeddings for all lessons. Educator or Admin only."""
    try:
        return await use_case.execute()
    except EmbeddingServiceError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.patch("/{lesson_id}", response_model=LessonOut)
@inject
async def update_lesson(
    user: EducatorUser,
    lesson_id: str,
    body: LessonUpdateDTO,
    use_case: FromDishka[UpdateLessonUseCase],
):
    res = await use_case.execute(lesson_id, body)
    if not res:
        raise HTTPException(status_code=404, detail="Lesson not found")
    return res


@router.post("/{lesson_id}/embeddings/reindex", response_model=LessonIndexOut)
@inject
async def reindex_lesson(
    user: EducatorUser,
    lesson_id: UUID,
    use_case: FromDishka[IndexLessonUseCase],
):
    try:
        result = await use_case.execute(lesson_id)
    except EmbeddingServiceError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    if result is None:
        raise HTTPException(status_code=404, detail="Lesson not found")
    return result


@router.delete("/{lesson_id}")
@inject
async def delete_lesson(
    user: EducatorUser,
    lesson_id: str,
    use_case: FromDishka[DeleteLessonUseCase],
    action: LessonDeleteAction = Query(default=LessonDeleteAction.UNASSIGN),
    reassign_to_lesson_id: str | None = Query(default=None),
):
    try:
        ok = await use_case.execute(
            lesson_id=lesson_id,
            action=action,
            reassign_to_lesson_id=reassign_to_lesson_id,
        )
        if not ok:
            raise HTTPException(status_code=404, detail="Lesson not found")
        return {"ok": True}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@router.get("/{lesson_slug}/metadata", response_model=LessonMetadataOut)
@inject
async def get_lesson_metadata(
    lesson_slug: str,
    _service: ManageService,
    use_case: FromDishka[GetLessonMetadataUseCase],
):
    """
    Get lesson metadata and component readiness (coding homework and game questions)
    used for validation by DUT-AI Manager.
    """
    return await use_case.execute(lesson_slug)


@router.get("/{lesson_slug}/exercises", response_model=LessonExercisesMetadataOutDTO)
@inject
async def get_lesson_exercises(
    lesson_slug: str,
    _service: ManageService,
    use_case: FromDishka[GetLessonExercisesUseCase],
):
    """
    Get all active coding exercises for a lesson.
    Used by DUT-AI Manager to track multi-exercise completion progress.
    """
    return await use_case.execute(lesson_slug)


@router.get("/{lesson_id}/videos", response_model=list[LessonVideoOut])
@inject
async def list_lesson_videos(
    lesson_id: UUID,
    user: CurrentUser,
    video_repo: FromDishka[ILessonVideoRepository],
):
    """List all reference videos for a lesson."""
    return await video_repo.list_by_lesson_id(lesson_id)


@router.put("/{lesson_id}/videos", response_model=list[LessonVideoOut])
@inject
async def sync_lesson_videos(
    lesson_id: UUID,
    payload: LessonVideoBatchSync,
    user: EducatorUser,
    use_case: FromDishka[SyncLessonVideosUseCase],
):
    """Batch update / sync reference videos for a lesson. Requires MANAGE_LESSON permission."""
    return await use_case.execute(lesson_id, payload.videos)


@router.get("/{lesson_id}/essay-questions", response_model=list[LessonEssayQuestionOut])
@inject
async def list_lesson_essay_questions(
    lesson_id: UUID,
    user: CurrentUser,
    use_case: FromDishka[ListLessonEssayQuestionsUseCase],
):
    """List all essay reflection questions for a lesson in display order."""
    return await use_case.execute(lesson_id)


@router.put("/{lesson_id}/essay-questions", response_model=list[LessonEssayQuestionOut])
@inject
async def sync_lesson_essay_questions(
    lesson_id: UUID,
    payload: LessonEssayQuestionBatchSync,
    user: EducatorUser,
    use_case: FromDishka[SyncLessonEssayQuestionsUseCase],
):
    """Atomically synchronize essay reflection questions for a lesson. Requires MANAGE_LESSON permission."""
    return await use_case.execute(lesson_id, payload.essay_questions)
