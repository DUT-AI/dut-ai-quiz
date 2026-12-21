from datetime import UTC, datetime

from dishka.integrations.fastapi import FromDishka, inject
from fastapi import APIRouter, Request

from apps.api.deps import CurrentUser
from apps.api.schemas.attempts import AttemptOut, UserAttemptItemOut
from core.security import decode_access_token
from modules.assessment.application.use_cases.attempts import ListUserAttemptsUseCase
from modules.identity.application.dtos import MeResponseDTO
from modules.identity.application.use_cases.me import GetProfileUseCase

router = APIRouter(prefix="/me", tags=["me"])


@router.get("", response_model=MeResponseDTO)
@inject
async def me(request: Request, use_case: FromDishka[GetProfileUseCase]):
    # Try to get access_token from Authorization Header first, then Cookie
    access_token = None
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.strip().startswith("Bearer "):
        access_token = auth_header.strip().split(" ", 1)[1].strip()
    if not access_token:
        access_token = request.cookies.get("access_token")

    data = await use_case.execute(access_token)

    claims = decode_access_token(access_token) if access_token else None
    expires_in = (
        max(0, int(claims["exp"] - datetime.now(UTC).timestamp()))
        if claims and "exp" in claims
        else None
    )
    return {"data": data, "is_success": True, "expires_in": expires_in}


@router.get("/attempts", response_model=list[UserAttemptItemOut])
@inject
async def list_my_attempts(
    user: CurrentUser,
    use_case: FromDishka[ListUserAttemptsUseCase],
):
    results = await use_case.execute(user.id)
    return [
        {
            "attempt": AttemptOut.model_validate(r["attempt"]),
            "exam_title": r["exam_title"],
        }
        for r in results
    ]
