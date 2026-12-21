from dishka.integrations.fastapi import FromDishka, inject
from fastapi import APIRouter

from apps.api.deps import CurrentUser
from apps.api.schemas.attempts import PresignBody, PresignUploadOut
from modules.media.application.use_cases.presign_upload import PresignUploadUseCase

router = APIRouter(prefix="/uploads", tags=["uploads"])


@router.post("/presign", response_model=PresignUploadOut)
@inject
async def presign(
    user: CurrentUser,
    body: PresignBody,
    use_case: FromDishka[PresignUploadUseCase],
):
    return await use_case(key=body.key, content_type=body.content_type)
