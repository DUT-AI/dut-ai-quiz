from dishka.integrations.fastapi import FromDishka, inject
from fastapi import APIRouter

from apps.api.deps import CurrentUser, SessionDep
from apps.api.schemas.attempts import PresignBody
from modules.media.application.use_cases.presign_upload import PresignUploadUseCase

router = APIRouter(prefix="/uploads", tags=["uploads"])


@router.post("/presign")
@inject
async def presign(
    session: SessionDep,
    user: CurrentUser,
    body: PresignBody,
    use_case: FromDishka[PresignUploadUseCase],
):
    return await use_case(key=body.key, content_type=body.content_type)
