import asyncio
from collections.abc import Callable
from typing import Any

from core.events.base import DomainEvent
from core.events.bus import EventBus


class SimpleEventBus(EventBus):
    """Asyncio fire-and-forget in-process event bus."""

    def __init__(self) -> None:
        self._handlers: dict[type[DomainEvent], list[Callable[[Any], Any]]] = {}

    async def publish(self, event: DomainEvent) -> None:
        event_type = type(event)
        if event_type in self._handlers:
            for handler in self._handlers[event_type]:
                asyncio.create_task(handler(event))

    def subscribe(
        self, event_type: type[DomainEvent], handler: Callable[[Any], Any]
    ) -> None:
        if event_type not in self._handlers:
            self._handlers[event_type] = []
        self._handlers[event_type].append(handler)
