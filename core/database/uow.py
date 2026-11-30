from typing import Protocol


class IUnitOfWork(Protocol):
    """Unit of Work contract for explicit transaction boundary control."""

    async def commit(self) -> None:
        """Commit all changes in the current transaction."""
        ...

    async def rollback(self) -> None:
        """Roll back all uncommitted changes in the current transaction."""
        ...
