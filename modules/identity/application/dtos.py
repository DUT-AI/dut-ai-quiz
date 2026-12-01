from pydantic import BaseModel


class LoginPayload(BaseModel):
    email: str
    password: str


class AuthTokens(BaseModel):
    access_token: str
    refresh_token: str
    expires_in: int = 0
    refresh_expires_in: int = 0


class UserOut(BaseModel):
    id: int
    name: str
    email: str
    avatar_url: str | None = None
    role: str = "guest"


class MeProfileDTO(BaseModel):
    id: int
    email: str
    name: str
    avatar_url: str | None = None
    role_names: list[str]
    quiz_role: str


class MeResponseDTO(BaseModel):
    data: MeProfileDTO
    is_success: bool = True
    expires_in: int | None = None
