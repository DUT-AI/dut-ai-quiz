import asyncio
import dataclasses

import pytest

from core.database import SqlAlchemyUnitOfWork
from core.events import DomainEvent, SimpleEventBus


@dataclasses.dataclass(frozen=True, kw_only=True)
class _SampleEvent(DomainEvent):
    value: int


@pytest.mark.asyncio
async def test_simple_event_bus_dispatches_registered_handler() -> None:
    bus = SimpleEventBus()
    received: list[int] = []

    async def handler(event: _SampleEvent) -> None:
        received.append(event.value)

    bus.subscribe(_SampleEvent, handler)
    await bus.publish(_SampleEvent(value=99))
    await asyncio.sleep(0.01)
    assert received == [99]


class _FakeSession:
    def __init__(self) -> None:
        self.committed = False
        self.rolled_back = False

    async def commit(self) -> None:
        self.committed = True

    async def rollback(self) -> None:
        self.rolled_back = True


@pytest.mark.asyncio
async def test_unit_of_work_commits_and_rolls_back() -> None:
    s1 = _FakeSession()
    uow1 = SqlAlchemyUnitOfWork(s1)  # type: ignore[arg-type]
    await uow1.commit()
    assert s1.committed is True
    assert s1.rolled_back is False

    s2 = _FakeSession()
    uow2 = SqlAlchemyUnitOfWork(s2)  # type: ignore[arg-type]
    await uow2.rollback()
    assert s2.committed is False
    assert s2.rolled_back is True
