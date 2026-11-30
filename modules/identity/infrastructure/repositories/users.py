from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.security.auth_types import UserSource
from modules.identity.domain.entities import UserEntity
from modules.identity.domain.interfaces import IUserRepository
from modules.identity.infrastructure.models.user import User


class UserRepository(IUserRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, user_id: int) -> UserEntity | None:
        stmt = select(User).where(User.id == user_id)
        result = await self._session.execute(stmt)
        m = result.scalar_one_or_none()
        return m.to_entity() if m else None

    async def get_by_email(self, email: str) -> UserEntity | None:
        stmt = select(User).where(User.email == email)
        result = await self._session.execute(stmt)
        m = result.scalar_one_or_none()
        return m.to_entity() if m else None

    async def add(self, entity: UserEntity) -> UserEntity:
        m = User.from_entity(entity)
        self._session.add(m)
        await self._session.flush()
        await self._session.refresh(m)
        return m.to_entity()

    async def update(self, entity: UserEntity) -> UserEntity:
        stmt = select(User).where(User.id == entity.id)
        result = await self._session.execute(stmt)
        m = result.scalar_one_or_none()
        if m:
            m.email = entity.email
            m.name = entity.name
            m.avatar_url = entity.avatar_url
            m.role = entity.role
            m.google_id = entity.google_id
            m.user_source = (
                entity.user_source.value
                if isinstance(entity.user_source, UserSource)
                else str(entity.user_source)
            )
            await self._session.flush()
            await self._session.refresh(m)
        return entity

    async def list_all(self) -> list[UserEntity]:
        stmt = select(User)
        result = await self._session.execute(stmt)
        users = result.scalars().all()
        return [u.to_entity() for u in users]

    async def flush(self) -> None:
        await self._session.flush()
