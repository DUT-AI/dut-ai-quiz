from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any, Protocol
from uuid import UUID

from modules.gamification.domain.entities import (
    GameSessionAnswerEntity,
    GameSessionEntity,
)
from modules.gamification.domain.value_objects import (
    GamificationItem,
    ItemExecutionContext,
    ItemExecutionResult,
)


class IGameSessionRepository(Protocol):
    """Interface protocol for GameSessionRepository database operations."""

    async def get(
        self, session_id: UUID, for_update: bool = False
    ) -> GameSessionEntity | None:
        """Get a game session entity by its UUID, optionally applying row-level lock."""
        ...

    async def list_history(self, user_id: int) -> list[GameSessionEntity]:
        """List game session history for a user, ordered by starting time descending."""
        ...

    async def add(self, entity: GameSessionEntity) -> GameSessionEntity:
        """Add a new game session entity to the store."""
        ...

    async def save(self, entity: GameSessionEntity) -> GameSessionEntity:
        """Save/update an existing game session entity in the store."""
        ...

    async def get_active_by_lesson(
        self, user_id: int, lesson_slug: str
    ) -> GameSessionEntity | None:
        """Get an active game session for a specific user and lesson slug."""
        ...

    async def count_completed_by_lesson(self, user_id: int, lesson_slug: str) -> int:
        """Count completed sessions for a specific user and lesson slug."""
        ...

    async def get_leaderboard_by_lesson(
        self, lesson_slug: str, limit: int = 100
    ) -> list[dict]:
        """Get the game leaderboard for a specific lesson."""
        ...

    async def list_completed_sessions_for_sync(self, lesson_slug: str) -> list[dict]:
        """List all completed game sessions for a lesson to synchronize to Manage."""
        ...

    async def list_completed_by_user_and_lesson(
        self, user_id: int, lesson_slug: str, limit: int = 50
    ) -> list[GameSessionEntity]:
        """List completed game sessions for a user and lesson slug, ordered by starting time descending."""
        ...


class IGameSessionAnswerRepository(Protocol):
    """Interface protocol for GameSessionAnswerRepository database operations."""

    async def add(self, answer: GameSessionAnswerEntity) -> GameSessionAnswerEntity:
        """Record an answer turn into the append-only ledger."""
        ...

    async def list_by_session(self, session_id: UUID) -> list[GameSessionAnswerEntity]:
        """List all answers recorded for a game session in chronological order."""
        ...

    async def get_by_turn(
        self, session_id: UUID, question_id: UUID
    ) -> GameSessionAnswerEntity | None:
        """Get the answer record for a specific turn in a session if already answered."""
        ...

    async def count_by_session(self, session_id: UUID) -> int:
        """Count total answers recorded for a session."""
        ...


class IGameLeaderboardCache(Protocol):
    """Cache port for lesson game leaderboards."""

    async def get(self, lesson_slug: str) -> list[Any] | None: ...

    async def set(self, lesson_slug: str, leaderboard: list[Any]) -> None: ...

    async def invalidate(self, lesson_slug: str) -> None: ...


if TYPE_CHECKING:
    from modules.gamification.domain.entities import GameSessionEntity


class IGameItemStrategy(ABC):
    @property
    @abstractmethod
    def item_type(self) -> GamificationItem:
        """The specific GamificationItem enum this strategy handles."""
        ...

    @property
    @abstractmethod
    def is_instant(self) -> bool:
        """Whether this item is activated immediately mid-question or as a turn-based buff."""
        ...

    @abstractmethod
    def validate(
        self, session: "GameSessionEntity", context: ItemExecutionContext
    ) -> None:
        """Validate preconditions for using this item."""
        ...

    @abstractmethod
    def calculate_price(
        self, session: "GameSessionEntity", context: ItemExecutionContext
    ) -> int:
        """Calculate the price required to use this item."""
        ...

    @abstractmethod
    async def apply(
        self, session: "GameSessionEntity", context: ItemExecutionContext
    ) -> ItemExecutionResult:
        """Apply the item's effects, mutate session state, and return execution outcome."""
        ...
