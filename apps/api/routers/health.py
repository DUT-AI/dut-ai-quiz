from fastapi import APIRouter

from apps.api.schemas.common import StatusOkResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=StatusOkResponse)
async def health():
    return {"status": "ok"}
