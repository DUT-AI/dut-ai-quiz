from sqlalchemy.ext.asyncio import AsyncSession

from core.database.uow import IUnitOfWork


class SqlAlchemyUnitOfWork(IUnitOfWork):
    """SQLAlchemy AsyncSession-backed Unit of Work."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def commit(self) -> None:
        await self._session.commit()

    async def rollback(self) -> None:
        await self._session.rollback()
