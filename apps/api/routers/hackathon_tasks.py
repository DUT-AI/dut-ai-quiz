from uuid import UUID

from dishka.integrations.fastapi import FromDishka, inject
from fastapi import APIRouter, HTTPException

from apps.api.deps import CurrentUser, ProjectDevUser
from apps.api.schemas.hackathons import HackathonTaskOut
from modules.hackathon.application.dtos.hackathon import (
    HackathonTaskCreate,
    HackathonTaskUpdate,
)
from modules.hackathon.application.use_cases import (
    CreateHackathonTaskUseCase,
    DeleteHackathonTaskUseCase,
    GetHackathonTaskUseCase,
    ListHackathonTasksUseCase,
    UpdateHackathonTaskUseCase,
)
from modules.identity.application.services.auth_roles import quiz_role_from_manage

router = APIRouter(prefix="/hackathons", tags=["hackathons"])


@router.get("/{hackathon_id}/tasks", response_model=list[HackathonTaskOut])
@inject
async def list_hackathon_tasks_route(
    user: CurrentUser,
    hackathon_id: UUID,
    use_case: FromDishka[ListHackathonTasksUseCase],
):
    rows = await use_case.execute(
        hackathon_id,
        user.id,
        quiz_role_from_manage(user.roles),
        is_admin=user.is_admin(),
    )
    if rows is None:
        raise HTTPException(status_code=404, detail="Not found")
    return rows


@router.post("/{hackathon_id}/tasks", response_model=HackathonTaskOut)
@inject
async def create_hackathon_task_route(
    user: ProjectDevUser,
    hackathon_id: UUID,
    body: HackathonTaskCreate,
    use_case: FromDishka[CreateHackathonTaskUseCase],
):
    try:
        res = await use_case.execute(
            hackathon_id,
            body,
            user.id,
            is_admin=user.is_admin(),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not res:
        raise HTTPException(status_code=404, detail="Not found")
    return res


@router.get("/{hackathon_id}/tasks/{task_id}", response_model=HackathonTaskOut)
@inject
async def get_hackathon_task_route(
    user: CurrentUser,
    hackathon_id: UUID,
    task_id: UUID,
    use_case: FromDishka[GetHackathonTaskUseCase],
):
    res = await use_case.execute(
        hackathon_id,
        task_id,
        user.id,
        quiz_role_from_manage(user.roles),
        is_admin=user.is_admin(),
    )
    if not res:
        raise HTTPException(status_code=404, detail="Not found")
    return res


@router.patch("/{hackathon_id}/tasks/{task_id}", response_model=HackathonTaskOut)
@inject
async def update_hackathon_task_route(
    user: ProjectDevUser,
    hackathon_id: UUID,
    task_id: UUID,
    body: HackathonTaskUpdate,
    use_case: FromDishka[UpdateHackathonTaskUseCase],
):
    try:
        res = await use_case.execute(
            hackathon_id,
            task_id,
            body,
            user.id,
            is_admin=user.is_admin(),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not res:
        raise HTTPException(status_code=404, detail="Not found")
    return res


@router.delete("/{hackathon_id}/tasks/{task_id}")
@inject
async def delete_hackathon_task_route(
    user: ProjectDevUser,
    hackathon_id: UUID,
    task_id: UUID,
    use_case: FromDishka[DeleteHackathonTaskUseCase],
):
    ok = await use_case.execute(
        hackathon_id,
        task_id,
        user.id,
        is_admin=user.is_admin(),
    )
    if not ok:
        raise HTTPException(status_code=404, detail="Not found")
    return {"ok": True}
