from pydantic import BaseModel


class OkResponse(BaseModel):
    ok: bool = True


class StatusOkResponse(BaseModel):
    status: str = "ok"
