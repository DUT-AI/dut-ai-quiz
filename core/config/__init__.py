"""Strictly scoped configuration singletons for dut-ai-quiz."""

from core.config.ai import AISettings, ai_settings
from core.config.app import AppSettings, app_settings
from core.config.auth import AuthSettings, auth_settings
from core.config.database import DatabaseSettings, db_settings
from core.config.homework import HomeworkSettings, homework_settings
from core.config.manage import ManageSettings, manage_settings
from core.config.pdf import PdfSettings, pdf_settings
from core.config.queues import QueueSettings, queue_settings
from core.config.redis import RedisSettings, redis_settings
from core.config.s3 import S3Settings, s3_settings
from core.config.sandbox import SandboxSettings, sandbox_settings

__all__ = [
    "AISettings",
    "AppSettings",
    "AuthSettings",
    "DatabaseSettings",
    "HomeworkSettings",
    "ManageSettings",
    "PdfSettings",
    "QueueSettings",
    "RedisSettings",
    "S3Settings",
    "SandboxSettings",
    "ai_settings",
    "app_settings",
    "auth_settings",
    "db_settings",
    "homework_settings",
    "manage_settings",
    "pdf_settings",
    "queue_settings",
    "redis_settings",
    "s3_settings",
    "sandbox_settings",
]
