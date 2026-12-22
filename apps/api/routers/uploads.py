from dishka.integrations.fastapi import FromDishka, inject
from fastapi import APIRouter, Response

from apps.api.deps import CurrentUser, SessionDep
from apps.api.schemas.attempts import PresignBody
from modules.media.application.dtos import PresignUploadOutDTO
from modules.media.application.use_cases.get_upload_image import GetUploadImageUseCase
from modules.media.application.use_cases.presign_upload import PresignUploadUseCase

router = APIRouter(prefix="/uploads", tags=["uploads"])


@router.post("/presign", response_model=PresignUploadOutDTO)
@inject
async def presign(
    session: SessionDep,
    user: CurrentUser,
    body: PresignBody,
    use_case: FromDishka[PresignUploadUseCase],
):
    return await use_case(key=body.key, content_type=body.content_type)


@router.get("/images/{key:path}", response_class=Response, response_model=None)
@inject
async def get_upload_image(
    key: str,
    user: CurrentUser,
    use_case: FromDishka[GetUploadImageUseCase],
) -> Response:
    image = await use_case.execute(key)
    return Response(
        image.content,
        media_type=image.content_type,
        headers={
            "Cache-Control": "private, max-age=300",
            "Vary": "Cookie, Authorization",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "sandbox; default-src 'none'; style-src 'unsafe-inline'",
        },
    )
