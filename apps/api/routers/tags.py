from uuid import UUID

from dishka.integrations.fastapi import FromDishka, inject
from fastapi import APIRouter

from apps.api.deps import CurrentUser, EducatorUser
from apps.api.schemas.common import StatusOkResponse
from apps.api.schemas.tags import TagOut
from modules.question_bank.application.dtos import TagCreateDTO
from modules.question_bank.application.use_cases import (
    CreateTagUseCase,
    DeleteTagUseCase,
    ListTagsUseCase,
)

router = APIRouter(prefix="/tags", tags=["tags"])


@router.get("", response_model=list[TagOut])
@inject
async def list_tags_route(
    user: CurrentUser,
    use_case: FromDishka[ListTagsUseCase],
):
    """Retrieve all tags. Accessible by any logged-in user."""
    return await use_case.execute()


@router.post("", response_model=TagOut)
@inject
async def create_tag_route(
    user: EducatorUser,
    body: TagCreateDTO,
    use_case: FromDishka[CreateTagUseCase],
):
    """Create a new tag. Educator or Admin only."""
    return await use_case.execute(body)


@router.delete("/{tag_id}", response_model=StatusOkResponse)
@inject
async def delete_tag_route(
    tag_id: UUID,
    user: EducatorUser,
    use_case: FromDishka[DeleteTagUseCase],
):
    """Delete a tag by its ID. Educator or Admin only."""
    await use_case.execute(tag_id)
    return {"status": "ok"}
