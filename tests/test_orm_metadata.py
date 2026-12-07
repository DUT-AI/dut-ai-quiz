"""Global SQLAlchemy ORM metadata & foreign-key resolution gates.

Ensures every worker and entrypoint registers all cross-module ORM tables
so SQLAlchemy never fails at runtime with NoReferencedTableError.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

ROOT_DIR = Path(__file__).resolve().parents[1]
MODULES_DIR = ROOT_DIR / "modules"
WORKERS_DIR = ROOT_DIR / "apps" / "worker"


def _discover_worker_modules() -> list[str]:
    return [
        f"apps.worker.{path.parent.name}.arq_tasks"
        for path in sorted(WORKERS_DIR.glob("*/arq_tasks.py"))
    ]


def test_register_all_models_covers_every_module_models_package() -> None:
    expected = sorted(
        f"modules.{path.parent.parent.name}.infrastructure.models"
        for path in MODULES_DIR.glob("*/infrastructure/models")
        if path.is_dir() and (path / "__init__.py").is_file()
    )
    assert expected, "Expected at least one module models package"

    code = (
        "import sys; "
        "from core.database import Base; "
        "from modules.models import register_all_models; "
        "register_all_models(); "
        f"expected = {expected!r}; "
        "missing = [m for m in expected if m not in sys.modules]; "
        "assert not missing, f'Missing from register_all_models: {missing}'; "
        "[m._sorted_tables for m in list(Base.registry.mappers)]; "
        "fk_targets = {fk.column.table.name for t in Base.metadata.tables.values() for fk in t.foreign_keys}; "
        "unresolved = fk_targets - set(Base.metadata.tables); "
        "assert not unresolved, f'Unresolved FK tables: {unresolved}'"
    )
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=ROOT_DIR,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("worker_module", _discover_worker_modules())
def test_worker_resolves_all_registered_sqlalchemy_foreign_keys(
    worker_module: str,
) -> None:
    code = (
        f"import {worker_module}; "
        "from core.database import Base; "
        "assert Base.registry.mappers, 'No ORM mappers registered'; "
        "[m._sorted_tables for m in list(Base.registry.mappers)]; "
        "fk_targets = {fk.column.table.name for t in Base.metadata.tables.values() for fk in t.foreign_keys}; "
        "unresolved = fk_targets - set(Base.metadata.tables); "
        "assert not unresolved, f'Unresolved FK tables: {unresolved}'"
    )
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=ROOT_DIR,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, f"{worker_module} failed:\n{result.stderr}"
