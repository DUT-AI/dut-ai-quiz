from uuid import UUID

from dishka.integrations.fastapi import FromDishka, inject
from fastapi import APIRouter, HTTPException

from apps.api.deps import CurrentUser, EducatorUser
from apps.api.schemas.attempts import (
    ActiveAttemptOut,
    AttemptAnswerOut,
    AttemptOut,
    AttemptReviewOut,
    AttemptSavedAnswerItem,
    FocusEventOut,
    GetAttemptOut,
    ShuffledQuestionOut,
    StartAttemptIn,
    StartAttemptOut,
)
from apps.api.schemas.common import OkResponse
from apps.api.schemas.questions import QuestionOut
from core.utils import now_utc
from modules.assessment.application.dtos.attempts import (
    AttemptAnswersPatch,
    FocusEventIn,
)
from modules.assessment.application.use_cases.attempts import (
    GetActiveAttemptUseCase,
    GetAttemptDetailUseCase,
    GetAttemptUseCase,
    ListExamAttemptsUseCase,
    PatchAttemptAnswersUseCase,
    RecordFocusEventUseCase,
    ReviewAttemptUseCase,
    StartAttemptUseCase,
    SubmitAttemptUseCase,
)
from modules.assessment.application.use_cases.exams import GetExamUseCase

router = APIRouter(tags=["attempts"])


@router.get(
    "/exams/{exam_id}/my-active-attempt", response_model=ActiveAttemptOut | None
)
@inject
async def my_active_attempt_route(
    user: CurrentUser,
    exam_id: UUID,
    use_case: FromDishka[GetActiveAttemptUseCase],
):
    att = await use_case.execute(exam_id, user.id)
    if not att:
        return None
    return ActiveAttemptOut(
        attempt_id=att.id,
        expires_at=att.expires_at,
        tab_out_count=att.tab_out_count,
        server_time=now_utc(),
    )


@router.post("/exams/{exam_id}/attempts", response_model=StartAttemptOut)
@inject
async def start_attempt_route(
    user: CurrentUser,
    exam_id: UUID,
    use_case: FromDishka[StartAttemptUseCase],
    body: StartAttemptIn | None = None,
):
    action = body.action if body else "start"
    result = await use_case.execute(exam_id, user.id, action=action)
    att = result["attempt"]
    return StartAttemptOut(
        attempt_id=att.id,
        expires_at=att.expires_at,
        tab_out_count=att.tab_out_count,
        questions=result["presentation"],
        is_resumed=result.get("is_resumed", False),
        saved_answers=[
            AttemptSavedAnswerItem(
                question_id=a.question_id,
                selected_option_id=a.selected_option_id,
            )
            for a in result.get("saved_answers", [])
        ],
        server_time=now_utc(),
    )


@router.get("/attempts/{attempt_id}", response_model=GetAttemptOut)
@inject
async def get_attempt_route(
    user: CurrentUser,
    attempt_id: UUID,
    use_case: FromDishka[GetAttemptUseCase],
):
    data = await use_case.execute(attempt_id, user.id)
    if not data:
        raise HTTPException(status_code=404, detail="Not found")
    att = data["attempt"]
    return GetAttemptOut(
        attempt=AttemptOut.model_validate(att),
        questions=[ShuffledQuestionOut.model_validate(q) for q in data["questions"]],
        saved_answers=[
            AttemptSavedAnswerItem(
                question_id=a.question_id,
                selected_option_id=a.selected_option_id,
            )
            for a in data.get("saved_answers", [])
        ],
        server_time=now_utc(),
    )


@router.patch("/attempts/{attempt_id}/answers", response_model=OkResponse)
@inject
async def patch_answers_route(
    user: CurrentUser,
    attempt_id: UUID,
    body: AttemptAnswersPatch,
    use_case: FromDishka[PatchAttemptAnswersUseCase],
):
    ok = await use_case.execute(attempt_id, user.id, body)
    if not ok:
        raise HTTPException(status_code=400, detail="Cannot save")
    return {"ok": True}


@router.post("/attempts/{attempt_id}/submit", response_model=AttemptOut)
@inject
async def submit_route(
    user: CurrentUser,
    attempt_id: UUID,
    use_case: FromDishka[SubmitAttemptUseCase],
):
    att, code = await use_case.execute(attempt_id, user.id)
    if code == "not_found":
        raise HTTPException(status_code=404, detail="Not found")
    if code == "bad_state":
        raise HTTPException(status_code=400, detail="Invalid state")
    if att is None:
        raise HTTPException(status_code=400, detail="Submit failed")
    return AttemptOut.model_validate(att)


@router.post(
    "/attempts/{attempt_id}/focus-events",
    response_model=FocusEventOut,
    response_model_exclude_none=True,
)
@inject
async def focus_events_route(
    user: CurrentUser,
    attempt_id: UUID,
    body: FocusEventIn,
    use_case: FromDishka[RecordFocusEventUseCase],
):
    out = await use_case.execute(attempt_id, user.id, body)
    if out is None:
        raise HTTPException(status_code=400, detail="Invalid attempt")
    return out


@router.get("/exams/{exam_id}/attempts", response_model=list[AttemptOut])
@inject
async def list_attempts_teacher(
    user: EducatorUser,
    exam_id: UUID,
    get_exam: FromDishka[GetExamUseCase],
    use_case: FromDishka[ListExamAttemptsUseCase],
):
    ex = await get_exam.execute(exam_id)
    if not ex or ex.created_by != user.id:
        raise HTTPException(status_code=404, detail="Not found")
    rows = await use_case.execute(exam_id)
    return [AttemptOut.model_validate(a) for a in rows]


@router.get("/attempts/{attempt_id}/detail", response_model=AttemptReviewOut)
@inject
async def attempt_detail_teacher(
    user: EducatorUser,
    attempt_id: UUID,
    get_exam: FromDishka[GetExamUseCase],
    use_case: FromDishka[GetAttemptDetailUseCase],
):
    data = await use_case.execute(attempt_id)
    if not data:
        raise HTTPException(status_code=404, detail="Not found")
    att = data["attempt"]
    ex = await get_exam.execute(att.exam_id)
    if not ex or ex.created_by != user.id:
        raise HTTPException(status_code=404, detail="Not found")
    return data


@router.get("/attempts/{attempt_id}/review", response_model=AttemptReviewOut)
@inject
async def review_attempt_student(
    user: CurrentUser,
    attempt_id: UUID,
    use_case: FromDishka[ReviewAttemptUseCase],
):
    data = await use_case.execute(attempt_id, user.id)
    return AttemptReviewOut(
        attempt=AttemptOut.model_validate(data["attempt"]),
        answers=[AttemptAnswerOut.model_validate(a) for a in data["answers"]],
        questions=[QuestionOut.model_validate(q) for q in data["questions"]],
    )
