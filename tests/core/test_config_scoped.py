import pytest

import core.config as config_pkg
from core.config import (
    ai_settings,
    app_settings,
    auth_settings,
    db_settings,
    homework_settings,
    manage_settings,
    pdf_settings,
    queue_settings,
    redis_settings,
    s3_settings,
    sandbox_settings,
)


def test_core_config_exposes_only_scoped_settings_without_monolithic_shim() -> None:
    assert not hasattr(config_pkg, "settings")
    assert app_settings.cors_origin_list
    assert db_settings.database_url
    assert redis_settings.redis_url
    assert s3_settings.s3_bucket_name
    assert auth_settings.jwt_algorithm
    assert manage_settings.manage_base_url
    assert ai_settings.embedding_dimensions == 1024
    assert homework_settings.homework_grading_timeout_seconds > 0
    assert sandbox_settings.sandbox_timeout_seconds > 0
    assert queue_settings.hackathon_queue_name.startswith("arq:")
    assert pdf_settings.pdf_max_size_mb > 0


def test_each_scoped_settings_rejects_unrelated_compatibility_fields() -> None:
    with pytest.raises(AttributeError):
        _ = db_settings.redis_url  # type: ignore[attr-defined]
    with pytest.raises(AttributeError):
        _ = auth_settings.s3_bucket_name  # type: ignore[attr-defined]
    with pytest.raises(AttributeError):
        _ = queue_settings.database_url  # type: ignore[attr-defined]
