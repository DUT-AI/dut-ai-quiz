import os
from uuid import UUID

from google import genai
from redis.asyncio import Redis

from core.config import ai_settings
from core.database import IUnitOfWork
from core.exceptions import ResourceConflictException, ServiceUnavailableException
from modules.question_bank.application.services import QuestionEmbeddingService
from modules.question_bank.domain.entities import QuestionEntity, QuestionStatus
from modules.question_bank.domain.interfaces import IQuestionRepository


class PublishQuestionUseCase:
    def __init__(
        self,
        redis: Redis,
        question_repo: IQuestionRepository,
        embeddings: QuestionEmbeddingService,
        uow: IUnitOfWork,
    ) -> None:
        self.redis = redis
        self.question_repo = question_repo
        self.embeddings = embeddings
        self.uow = uow

    async def execute(self, question_id: UUID, admin_id: int) -> QuestionEntity | None:
        q = await self.question_repo.get(question_id, for_update=True)
        if not q or q.status != QuestionStatus.DRAFT:
            return None

        lock_key = f"lock:question:{question_id}"
        current_lock = await self.redis.get(lock_key)
        if current_lock and current_lock != str(admin_id):
            raise ResourceConflictException("Question is currently locked by another admin")

        if not await self.embeddings.prepare_for_publication(q):
            raise ServiceUnavailableException("Chưa tạo được embedding. Vui lòng thử lại.")
        q.status = QuestionStatus.PUBLIC
        published = await self.question_repo.update(q)
        await self.uow.commit()
        await self.redis.delete(lock_key)
        return published


class HeartbeatQuestionUseCase:
    def __init__(self, redis: Redis, question_repo: IQuestionRepository) -> None:
        self.redis = redis
        self.question_repo = question_repo

    async def execute(self, question_id: UUID, admin_id: int) -> bool:
        q = await self.question_repo.get(question_id)
        if not q or q.status != QuestionStatus.DRAFT:
            return False

        lock_key = f"lock:question:{question_id}"
        current_lock = await self.redis.get(lock_key)
        if current_lock and current_lock != str(admin_id):
            return False

        await self.redis.setex(lock_key, 60, str(admin_id))
        return True


class AiRegenerateSolutionUseCase:
    def __init__(self, question_repo: IQuestionRepository) -> None:
        self.question_repo = question_repo

    async def execute(
        self, question_id: UUID, custom_prompt: str | None = None
    ) -> QuestionEntity | None:
        q = await self.question_repo.get(question_id, for_update=True)
        if not q or q.status != QuestionStatus.DRAFT:
            return None

        api_key = ai_settings.gemini_api_key or os.environ.get("GEMINI_API_KEY")
        if not api_key:
            raise ServiceUnavailableException("GEMINI_API_KEY is missing")

        client = genai.Client(api_key=api_key)
        prompt = f"Solve the following multiple-choice question step-by-step.\nQuestion:\n{q.content}\n"
        if custom_prompt:
            prompt += f"\nAdditional Instructions from Teacher:\n{custom_prompt}\n"

        response = client.models.generate_content(
            model="gemma-4-31b-it", contents=prompt
        )

        q.solution = response.text
        q.is_solution_ai_generated = True

        return await self.question_repo.update(q)
