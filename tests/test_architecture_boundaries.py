"""Architectural purity and dependency boundary gate tests.

Enforces the modular three-layer architecture:
- core/ must not import modules/ or apps/ (nor FastAPI/ARQ/heavy worker libs)
- modules/<m>/domain/ must not import infrastructure frameworks or apps/
- modules/<m>/application/ must not import *.infrastructure*
- modules/<m>/ must not import ORM models from another module (modules.<other>.infrastructure.models)
- modules/ must not import apps/
- apps/api/ must not import apps/worker/
- apps/worker/<w>/ must not import apps/api/ or sibling workers
- No file in core/, modules/, or apps/ may import a monolithic `settings` compatibility shim
"""

from __future__ import annotations

import ast
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
CORE_DIR = ROOT_DIR / "core"
MODULES_DIR = ROOT_DIR / "modules"
APPS_DIR = ROOT_DIR / "apps"

FORBIDDEN_DOMAIN_FRAMEWORKS = {
    "fastapi",
    "starlette",
    "sqlalchemy",
    "sqlmodel",
    "arq",
    "redis",
    "boto3",
    "httpx",
    "docker",
    "opendataloader_pdf",
    "paddleocr",
}


def _iter_py_files(base: Path, *, exclude_dirs: set[str] | None = None) -> list[Path]:
    if not base.exists():
        return []
    excluded = exclude_dirs or set()
    files: list[Path] = []
    for path in sorted(base.rglob("*.py")):
        rel_parts = set(path.relative_to(base).parts)
        if "__pycache__" in rel_parts or ".venv" in rel_parts:
            continue
        if excluded & rel_parts:
            continue
        files.append(path)
    return files


def _extract_imports(path: Path) -> list[tuple[str, list[str]]]:
    """Return list of (module_name, imported_names) for every import statement."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    imports: list[tuple[str, list[str]]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.append((alias.name, []))
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            names = [alias.name for alias in node.names]
            imports.append((mod, names))
    return imports


def test_core_layer_has_no_module_or_app_imports() -> None:
    violations: list[str] = []
    for py_file in _iter_py_files(CORE_DIR):
        rel = py_file.relative_to(ROOT_DIR)
        for mod, _ in _extract_imports(py_file):
            top = mod.split(".", 1)[0]
            if top in {"modules", "apps", "app", "fastapi", "arq"}:
                violations.append(f"{rel}: forbidden import '{mod}'")
    assert not violations, "\n".join(violations)


def test_modules_never_import_apps() -> None:
    violations: list[str] = []
    for py_file in _iter_py_files(MODULES_DIR):
        rel = py_file.relative_to(ROOT_DIR)
        rel_parts = set(rel.parts)
        is_infra = "infrastructure" in rel_parts
        for mod, _ in _extract_imports(py_file):
            top = mod.split(".", 1)[0]
            if top in {"apps", "app", "fastapi"} or top.startswith("worker_"):
                violations.append(f"{rel}: forbidden import '{mod}'")
            if top == "arq" and not is_infra:
                violations.append(f"{rel}: forbidden non-infra import '{mod}'")
    assert not violations, "\n".join(violations)


def test_module_domain_layers_are_framework_pure() -> None:
    violations: list[str] = []
    if not MODULES_DIR.exists():
        return
    for module_dir in sorted(MODULES_DIR.iterdir()):
        domain_dir = module_dir / "domain"
        if not domain_dir.is_dir():
            continue
        for py_file in _iter_py_files(domain_dir):
            rel = py_file.relative_to(ROOT_DIR)
            for mod, _ in _extract_imports(py_file):
                top = mod.split(".", 1)[0]
                if top in FORBIDDEN_DOMAIN_FRAMEWORKS:
                    violations.append(f"{rel}: forbidden framework import '{mod}'")
                if f"modules.{module_dir.name}.infrastructure" in mod:
                    violations.append(f"{rel}: domain imports infrastructure '{mod}'")
    assert not violations, "\n".join(violations)


def test_delivery_apps_have_zero_cross_app_dependencies() -> None:
    violations: list[str] = []

    api_dir = APPS_DIR / "api"
    for py_file in _iter_py_files(api_dir):
        rel = py_file.relative_to(ROOT_DIR)
        for mod, _ in _extract_imports(py_file):
            if mod.startswith("apps.worker") or mod.startswith("worker_"):
                violations.append(f"{rel}: API imports worker '{mod}'")

    worker_root = APPS_DIR / "worker"
    if worker_root.exists():
        for worker_dir in sorted(worker_root.iterdir()):
            if not worker_dir.is_dir() or worker_dir.name.startswith("__"):
                continue
            for py_file in _iter_py_files(worker_dir):
                rel = py_file.relative_to(ROOT_DIR)
                for mod, _ in _extract_imports(py_file):
                    if mod == "app" or mod.startswith(("app.", "apps.api", "fastapi")):
                        violations.append(f"{rel}: worker imports API/fastapi '{mod}'")
                    if mod.startswith("apps.worker."):
                        parts = mod.split(".")
                        if len(parts) >= 3 and parts[2] != worker_dir.name:
                            violations.append(
                                f"{rel}: worker imports sibling worker '{mod}'"
                            )

    assert not violations, "\n".join(violations)


def test_no_monolithic_settings_shim() -> None:
    import core.config as config_pkg

    assert not hasattr(config_pkg, "settings"), (
        "core.config must NOT expose a monolithic 'settings' compatibility shim"
    )

    violations: list[str] = []
    for root in (CORE_DIR, MODULES_DIR, APPS_DIR):
        for py_file in _iter_py_files(root):
            rel = py_file.relative_to(ROOT_DIR)
            tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom) and node.module:
                    if node.module == "app.config":
                        violations.append(f"{rel}: legacy import 'from app.config'")
                    if node.module == "core.config" and any(
                        alias.name == "settings" for alias in node.names
                    ):
                        violations.append(
                            f"{rel}: forbidden monolithic import 'from core.config import settings'"
                        )
    assert not violations, "\n".join(violations)


def test_module_application_layers_never_import_infrastructure() -> None:
    violations: list[str] = []
    if not MODULES_DIR.exists():
        return
    for module_dir in sorted(MODULES_DIR.iterdir()):
        app_dir = module_dir / "application"
        if not app_dir.is_dir():
            continue
        for py_file in _iter_py_files(app_dir):
            rel = py_file.relative_to(ROOT_DIR)
            for mod, names in _extract_imports(py_file):
                parts = mod.split(".") if mod else []
                if "infrastructure" in parts or "infrastructure" in names:
                    violations.append(
                        f"{rel}: application imports infrastructure '{mod}'"
                    )
    assert not violations, "\n".join(violations)


def test_no_cross_module_orm_model_imports() -> None:
    violations: list[str] = []
    if not MODULES_DIR.exists():
        return
    for module_dir in sorted(MODULES_DIR.iterdir()):
        if not module_dir.is_dir() or module_dir.name.startswith("__"):
            continue
        for py_file in _iter_py_files(module_dir):
            rel = py_file.relative_to(ROOT_DIR)
            for mod, names in _extract_imports(py_file):
                if not mod.startswith("modules."):
                    continue
                parts = mod.split(".")
                if len(parts) < 3 or parts[1] == module_dir.name:
                    continue
                if parts[2] == "infrastructure" and (
                    (len(parts) >= 4 and parts[3] == "models") or "models" in names
                ):
                    violations.append(f"{rel}: cross-module ORM model import '{mod}'")
    assert not violations, "\n".join(violations)


def test_no_naive_datetime_now() -> None:
    violations: list[str] = []
    for root in (CORE_DIR, MODULES_DIR, APPS_DIR / "api", APPS_DIR / "worker"):
        for py_file in _iter_py_files(root):
            rel = py_file.relative_to(ROOT_DIR)
            tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                if isinstance(node.func, ast.Attribute) and node.func.attr in {
                    "now",
                    "utcnow",
                }:
                    if (
                        isinstance(node.func.value, ast.Name)
                        and node.func.value.id == "datetime"
                    ):
                        if node.func.attr == "utcnow" or (
                            not node.args and not node.keywords
                        ):
                            violations.append(
                                f"{rel}:{node.lineno}: naive datetime.{node.func.attr}() forbidden (use core.utils.now_utc or datetime.now(UTC))"
                            )
    assert not violations, "\n".join(violations)
