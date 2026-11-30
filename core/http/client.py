from collections.abc import AsyncIterable

import httpx
from dishka import Provider, Scope, provide


class HttpClientProvider(Provider):
    """Dishka provider for shared async HTTPX client."""

    @provide(scope=Scope.APP)
    async def get_http_client(self) -> AsyncIterable[httpx.AsyncClient]:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(timeout=30.0, connect=10.0)
        ) as client:
            yield client
