import httpx
from dishka import Provider, Scope, provide
from redis.asyncio import Redis

from core.config import redis_settings
from modules.identity.application.services import AuthSessionService, UserService
from modules.identity.application.use_cases import (
    GetProfileUseCase,
    GoogleAuthUseCase,
    LoginByManageAccountUseCase,
    LogoutUseCase,
    RefreshTokensUseCase,
)
from modules.identity.domain.interfaces import (
    IAuthSessionRepository,
    IDUTAIManageCache,
    IGoogleOAuthClient,
    IManageService,
    IProfileCache,
    ITokenService,
    IUserRepository,
)
from modules.identity.infrastructure.adapters import (
    DUTAIManageCache,
    DUTAIManageService,
    GoogleOAuthClient,
    ProfileCache,
    TokenService,
)
from modules.identity.infrastructure.repositories import (
    AuthSessionRepository,
    UserRepository,
)


class IdentityProvider(Provider):
    """Dishka DI provider for the Identity domain."""

    # Repositories (REQUEST)
    user_repo = provide(UserRepository, provides=IUserRepository, scope=Scope.REQUEST)
    auth_session_repo = provide(
        AuthSessionRepository, provides=IAuthSessionRepository, scope=Scope.REQUEST
    )

    # Services & Clients (APP)
    token_service = provide(TokenService, provides=ITokenService, scope=Scope.APP)

    @provide(scope=Scope.APP)
    def profile_cache(self, redis: Redis) -> ProfileCache:
        return ProfileCache(redis, ttl=redis_settings.auth_cache_ttl)

    @provide(scope=Scope.APP)
    def profile_cache_iface(self, cache: ProfileCache) -> IProfileCache:
        return cache

    @provide(scope=Scope.APP)
    def manage_cache(self, redis: Redis) -> IDUTAIManageCache:
        return DUTAIManageCache(redis, ttl=300)

    @provide(scope=Scope.APP)
    def google_oauth_client(self, client: httpx.AsyncClient) -> IGoogleOAuthClient:
        return GoogleOAuthClient(client)

    @provide(scope=Scope.APP)
    def manage_service(
        self, client: httpx.AsyncClient, cache: IDUTAIManageCache
    ) -> IManageService:
        return DUTAIManageService(client, cache)

    # Application Services & Use Cases (REQUEST)
    auth_session_service = provide(AuthSessionService, scope=Scope.REQUEST)
    refresh_tokens_use_case = provide(RefreshTokensUseCase, scope=Scope.REQUEST)
    proxy_login_use_case = provide(LoginByManageAccountUseCase, scope=Scope.REQUEST)
    google_auth_use_case = provide(GoogleAuthUseCase, scope=Scope.REQUEST)
    logout_use_case = provide(LogoutUseCase, scope=Scope.REQUEST)
    get_profile_use_case = provide(GetProfileUseCase, scope=Scope.REQUEST)

    @provide(scope=Scope.REQUEST)
    def user_service(
        self,
        user_repo: IUserRepository,
        manage_client: IManageService,
        redis: Redis,
    ) -> UserService:
        return UserService(user_repo, manage_client, redis)
