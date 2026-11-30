from uuid import UUID

from dishka.integrations.fastapi import FromDishka, inject
from fastapi import APIRouter, HTTPException

from apps.api.deps import CurrentUser, TeacherUser
from apps.api.schemas.exam_attempts import (
    DeleteAttemptResponse,
    StudentExamAttemptsResponse,
)
from apps.api.schemas.exams import (
    ExamCreate,
    ExamOut,
    ExamQuestionsPut,
    ExamUpdate,
)
from apps.api.schemas.questions import QuestionOut
from apps.api.schemas.stats import ExamStatsOut
from core.security.auth_types import SystemPermission
from core.utils import now_ict
from modules.assessment.application.use_cases.exams import (
    CreateExamUseCase,
    DeleteExamUseCase,
    GetExamUseCase,
    ListExamQuestionsUseCase,
    ListExamsUseCase,
    SetExamQuestionsUseCase,
    UpdateExamUseCase,
)
from modules.assessment.application.use_cases.exams.delete_exam_attempt_uc import (
    DeleteExamAttemptUseCase,
)
from modules.assessment.application.use_cases.exams.get_student_attempts_uc import (
    GetStudentAttemptsUseCase,
)
from modules.assessment.application.use_cases.exams.manage_focus_events_uc import (
    ClearAttemptFocusEventsUseCase,
    DeleteFocusEventUseCase,
)
from modules.assessment.application.use_cases.exams.stats_use_case import (
    GetExamStatsUseCase,
)
from modules.identity.application.services.auth_roles import quiz_role_from_manage

router = APIRouter(prefix="/exams", tags=["exams"])


@router.get("", response_model=list[ExamOut])
@inject
async def list_exams_route(user: CurrentUser, use_case: FromDishka[ListExamsUseCase]):
    if user.has_permission(SystemPermission.MANAGE_EXAM):
        return await use_case.execute_for_teacher(user.id)
    return await use_case.execute_for_student(user.id, now_ict())


@router.post("", response_model=ExamOut)
@inject
async def create_exam_route(
    user: TeacherUser, body: ExamCreate, use_case: FromDishka[CreateExamUseCase]
):
    return await use_case.execute(body, user.id)


@router.get("/{exam_id}", response_model=ExamOut)
@inject
async def get_exam_route(
    user: CurrentUser, exam_id: UUID, use_case: FromDishka[GetExamUseCase]
):
    ex = await use_case.execute(
        exam_id, user_id=user.id, role=quiz_role_from_manage(user.roles)
    )
    if not ex:
        raise HTTPException(status_code=404, detail="Not found")
    if not user.has_permission(SystemPermission.MANAGE_EXAM):
        if not ex.is_published:
            raise HTTPException(status_code=404, detail="Not found")
    return ex


@router.patch("/{exam_id}", response_model=ExamOut)
@inject
async def update_exam_route(
    user: TeacherUser,
    exam_id: UUID,
    body: ExamUpdate,
    use_case: FromDishka[UpdateExamUseCase],
):
    ex = await use_case.execute(exam_id, body, user.id)
    if not ex:
        raise HTTPException(status_code=404, detail="Not found")
    return ex


@router.delete("/{exam_id}")
@inject
async def delete_exam_route(
    user: TeacherUser, exam_id: UUID, use_case: FromDishka[DeleteExamUseCase]
):
    ok = await use_case.execute(exam_id, user.id)
    if not ok:
        raise HTTPException(status_code=404, detail="Not found")
    return {"ok": True}


@router.get("/{exam_id}/questions", response_model=list[QuestionOut])
@inject
async def get_exam_questions_route(
    user: TeacherUser, exam_id: UUID, use_case: FromDishka[ListExamQuestionsUseCase]
):
    rows = await use_case.execute(exam_id, user.id)
    if rows is None:
        raise HTTPException(status_code=404, detail="Not found")
    return rows


@router.put("/{exam_id}/questions")
@inject
async def put_exam_questions(
    user: TeacherUser,
    exam_id: UUID,
    body: ExamQuestionsPut,
    use_case: FromDishka[SetExamQuestionsUseCase],
):
    ok = await use_case.execute(exam_id, body.question_ids, user.id)
    if not ok:
        raise HTTPException(status_code=404, detail="Not found")
    return {"ok": True}


@router.get("/{exam_id}/stats", response_model=ExamStatsOut)
@inject
async def get_exam_stats_route(
    user: TeacherUser,
    exam_id: UUID,
    use_case: FromDishka[GetExamStatsUseCase],
):
    stats = await use_case.execute(exam_id)
    return stats


@router.get(
    "/{exam_id}/students/{student_id}/attempts",
    response_model=StudentExamAttemptsResponse,
)
@inject
async def get_student_attempts_route(
    user: TeacherUser,
    exam_id: UUID,
    student_id: int,
    use_case: FromDishka[GetStudentAttemptsUseCase],
):
    return await use_case.execute(exam_id, student_id)


@router.delete(
    "/{exam_id}/attempts/{attempt_id}",
    response_model=DeleteAttemptResponse,
)
@inject
async def delete_exam_attempt_route(
    user: TeacherUser,
    exam_id: UUID,
    attempt_id: UUID,
    use_case: FromDishka[DeleteExamAttemptUseCase],
):
    role = getattr(user, "role", "educator")
    user_id = getattr(user, "id", 0)
    return await use_case.execute(
        exam_id=exam_id,
        attempt_id=attempt_id,
        operator_user_id=user_id,
        operator_role=role,
    )


@router.delete(
    "/{exam_id}/attempts/{attempt_id}/focus-events/{event_id}",
)
@inject
async def delete_focus_event_route(
    user: TeacherUser,
    exam_id: UUID,
    attempt_id: UUID,
    event_id: UUID,
    use_case: FromDishka[DeleteFocusEventUseCase],
):
    user_id = getattr(user, "id", 0)
    role_val = getattr(user, "role", "educator")
    return await use_case.execute(
        exam_id=exam_id,
        attempt_id=attempt_id,
        event_id=event_id,
        user_id=user_id,
        user_role=role_val,
    )


@router.delete(
    "/{exam_id}/attempts/{attempt_id}/focus-events",
)
@inject
async def clear_attempt_focus_events_route(
    user: TeacherUser,
    exam_id: UUID,
    attempt_id: UUID,
    use_case: FromDishka[ClearAttemptFocusEventsUseCase],
):
    user_id = user.id
    role_val = user.roles
    return await use_case.execute(
        exam_id=exam_id,
        attempt_id=attempt_id,
        user_id=user_id,
        user_role=role_val,
    )
