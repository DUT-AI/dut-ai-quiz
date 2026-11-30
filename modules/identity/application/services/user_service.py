import asyncio

from loguru import logger
from redis.asyncio import Redis

from core.config import auth_settings
from modules.identity.application.dtos import UserOut
from modules.identity.application.services.auth_roles import quiz_role_from_manage
from modules.identity.domain.interfaces import IManageService, IUserRepository


class UserService:
    def __init__(
        self,
        user_repo: IUserRepository,
        manage_client: IManageService,
        redis: Redis | None = None,
    ) -> None:
        self.user_repo = user_repo
        self.manage_client = manage_client
        self._redis = redis

    async def get_user_info(self, user_id: int) -> UserOut | None:
        if auth_settings.auth_dev_bypass and user_id == auth_settings.auth_dev_user_id:
            rn = auth_settings.auth_dev_role_name
            role = rn if isinstance(rn, str) else (rn[0] if rn else "admin")
            return UserOut(
                id=user_id,
                name=f"Dev User ({role})",
                email="dev@dutai.site",
                avatar_url=None,
                role=role,
            )

        u = await self.user_repo.get_by_id(user_id)
        if u:
            return UserOut(
                id=u.id or 0,
                name=u.name or u.email,
                email=u.email,
                avatar_url=u.avatar_url,
                role=u.role or "guest",
            )

        cache_key = f"user:info:{user_id}"
        if self._redis:
            try:
                cached_data = await self._redis.get(cache_key)
                if cached_data:
                    return UserOut.model_validate_json(cached_data)
            except Exception as e:
                logger.warning(f"Error reading user cache for {user_id}: {e}")

        try:
            profile = await self.manage_client.get_profile(user_id)
            if profile:
                quiz_role = "guest"
                try:
                    quiz_role = quiz_role_from_manage(profile.role_names)
                except Exception:
                    pass

                user_out = UserOut(
                    id=user_id,
                    name=profile.name,
                    email=profile.email,
                    avatar_url=profile.avatar_url,
                    role=quiz_role,
                )

                if self._redis:
                    try:
                        await self._redis.set(
                            cache_key, user_out.model_dump_json(), ex=600
                        )
                    except Exception as e:
                        logger.warning(f"Error caching user info for {user_id}: {e}")

                return user_out
        except Exception as e:
            logger.warning(
                f"Error fetching profile from Manage Service for user {user_id}: {e}"
            )

        if auth_settings.auth_dev_bypass:
            return UserOut(
                id=user_id,
                name=f"User #{user_id}",
                email=f"user{user_id}@dutai.site",
                avatar_url=None,
                role="guest",
            )

        return None

    async def resolve_authors(self, comments: list) -> None:
        if not comments:
            return

        user_ids = set()

        def collect_ids(c):
            user_ids.add(c.user_id)
            if c.replies:
                for r in c.replies:
                    collect_ids(r)

        for c in comments:
            collect_ids(c)

        async def resolve_one(uid: int):
            try:
                return uid, await self.get_user_info(uid)
            except Exception as e:
                logger.error(f"Error resolving profile for user {uid}: {e}")
                return uid, None

        results = await asyncio.gather(*(resolve_one(uid) for uid in user_ids))
        user_map = {uid: u for uid, u in results if u}

        def populate(c):
            user = user_map.get(c.user_id)
            if user:
                c.user_name = user.name
                c.user_avatar = user.avatar_url
                c.user_role = user.role
            else:
                c.user_role = "guest"

            if c.replies:
                for r in c.replies:
                    populate(r)

        for c in comments:
            populate(c)
