from dishka import make_async_container
from dishka.integrations.fastapi import setup_dishka

from core.ai import AIProvider
from core.cache import RedisProvider
from core.database import DatabaseProvider
from core.events import BusProvider
from core.http import HttpClientProvider
from core.storage import StorageProvider
from modules.assessment.di import AssessmentProvider, register_assessment_event_handlers
from modules.comment.di import CommentProvider
from modules.gamification.di import GamificationProvider
from modules.hackathon.di import HackathonProvider
from modules.homework.di import HomeworkProvider
from modules.identity.di import IdentityProvider
from modules.learning.di import LearningProvider
from modules.media.di import MediaProvider
from modules.pdf_import.di import PdfImportProvider
from modules.question_bank.di import QuestionBankProvider


def setup_di(app) -> None:
    """Build and attach the Dishka AsyncContainer to the FastAPI application."""
    container = make_async_container(
        DatabaseProvider(),
        RedisProvider(),
        StorageProvider(),
        BusProvider(),
        HttpClientProvider(),
        AIProvider(),
        IdentityProvider(),
        LearningProvider(),
        QuestionBankProvider(),
        PdfImportProvider(),
        HomeworkProvider(),
        HackathonProvider(),
        AssessmentProvider(),
        GamificationProvider(),
        CommentProvider(),
        MediaProvider(),
    )
    app.state.dishka_container = container
    setup_dishka(container, app)


async def register_event_handlers(container) -> None:
    """Subscribe domain event handlers after container initialization."""
    await register_assessment_event_handlers(container)
