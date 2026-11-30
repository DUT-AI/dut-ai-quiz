"""Alembic env — async engine (asyncpg) + shared Core/Module metadata."""

from __future__ import annotations

import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import create_async_engine

import modules.assessment.infrastructure.models  # noqa: F401
import modules.comment.infrastructure.models  # noqa: F401
import modules.gamification.infrastructure.models  # noqa: F401
import modules.hackathon.infrastructure.models  # noqa: F401
import modules.homework.infrastructure.models  # noqa: F401
import modules.identity.infrastructure.models  # noqa: F401
import modules.learning.infrastructure.models  # noqa: F401
import modules.pdf_import.infrastructure.models  # noqa: F401
import modules.question_bank.infrastructure.models  # noqa: F401
from core.config import db_settings
from core.database.base import Base

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = [Base.metadata]


def run_migrations_offline() -> None:
    context.configure(
        url=db_settings.database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(
        connection=connection, target_metadata=target_metadata, compare_type=True
    )

    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    connectable = create_async_engine(db_settings.database_url, poolclass=pool.NullPool)

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
