from loguru import logger

from core.config import auth_settings
from core.exceptions import AppException
from modules.identity.application.dtos import AuthTokens, LoginPayload
from modules.identity.application.services import AuthSessionService
from modules.identity.domain.interfaces import IManageService


class LoginByManageAccountUseCase:
    def __init__(
        self, manage_client: IManageService, sessions: AuthSessionService
    ) -> None:
        self._manage_client = manage_client
        self._sessions = sessions

    async def execute(self, payload: LoginPayload) -> AuthTokens:
        if auth_settings.auth_dev_bypass:
            rn = auth_settings.auth_dev_role_name
            roles = [rn] if isinstance(rn, str) else (rn or ["admin"])
            return await self._sessions.create(
                auth_settings.auth_dev_user_id, "MANAGE", roles
            )

        try:
            tokens = await self._manage_client.login(payload.model_dump())
            if not tokens or not tokens.access_token:
                raise AppException("Tên đăng nhập hoặc mật khẩu không chính xác", 400)

            manage_access_token = tokens.access_token
            profile = await self._manage_client.get_own_profile(manage_access_token)
            if not profile:
                raise AppException(
                    "Không thể tải thông tin cá nhân từ hệ thống quản lý", 400
                )

            return await self._sessions.create(
                profile.id, "MANAGE", profile.role_names or ["guest"]
            )
        except AppException:
            raise
        except Exception as e:
            logger.exception(f"Unexpected error during proxy login: {e}")
            raise AppException(f"Đăng nhập thất bại: {str(e)}", 500) from e
