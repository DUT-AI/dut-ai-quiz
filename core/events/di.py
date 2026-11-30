from dishka import Provider, Scope, provide

from core.events.bus import EventBus
from core.events.simple_bus import SimpleEventBus


class BusProvider(Provider):
    """Dishka provider for the shared in-process EventBus."""

    scope = Scope.APP

    @provide
    def event_bus(self) -> EventBus:
        return SimpleEventBus()
