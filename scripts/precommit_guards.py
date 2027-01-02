#!/usr/bin/env python3
"""
DUT AI Quiz — Pre-commit & CI Architecture / Quality Guardrails.

Prevents regressions across Backend (Python) and Frontend (Next.js / TypeScript):
- Backend: UTC-only datetimes (no utcnow / naive now / manual UTC+7), no debugger, no bare except.
- Frontend: no `any`, no direct `localStorage`, no `console.log`, centralized datetime formatting,
  `dangerouslySetInnerHTML` allowlist, and `package.json` dependency compatibility (e.g. remark-math/rehype-katex).
- Common: no accidental `.env` or scratch/temp files committed.

Usage:
  python3 scripts/precommit_guards.py [--scope all|backend|frontend]
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB_ROOT = ROOT / "apps" / "web"

BACKEND_DIRS = ("core", "modules", "apps/api", "apps/worker")
SKIP_DIRS = {
    "node_modules",
    ".next",
    ".next-dev",
    "public",
    ".git",
    "__pycache__",
    ".venv",
    "playwright-report",
    "test-results",
}

DANGEROUS_HTML_ALLOWLIST = {
    "components/markdown.tsx",
    "features/lessons/components/code-block.tsx",
    "features/lessons/components/mermaid-block.tsx",
    "features/lessons/components/mermaid-modal.tsx",
}

FORBIDDEN_STAGED_PATTERNS = [
    (re.compile(r"(^|/)scratch-test\.[^/]+$"), "File nháp scratch-test không được commit"),
    (
        re.compile(r"(^|/)\.env(\.(local|docker))?$"),
        "Không được commit file .env chứa secret",
    ),
    (re.compile(r"\.(bak|orig|swp|swo)$"), "File backup/swap không được commit"),
]


def parse_major(version_spec: str) -> int | None:
    match = re.search(r"(\d+)", version_spec or "")
    return int(match.group(1)) if match else None


def check_staged_filenames() -> list[str]:
    errors: list[str] = []
    try:
        out = subprocess.check_output(
            ["git", "diff", "--cached", "--name-only", "--diff-filter=ACM"],
            cwd=ROOT,
            text=True,
            stderr=subprocess.DEVNULL,
        )
    except Exception:
        return errors

    for raw in out.splitlines():
        path = raw.strip()
        if not path:
            continue
        for pat, msg in FORBIDDEN_STAGED_PATTERNS:
            if pat.search(path):
                errors.append(f"[COMMON] {path}: {msg}")
    return errors


def check_backend() -> list[str]:
    errors: list[str] = []
    rules = [
        (
            "BE-TZ-1",
            re.compile(r"\bdatetime\.utcnow\s*\("),
            "Cấm dùng datetime.utcnow() — hãy dùng datetime.now(timezone.utc) hoặc helper trong core/utils/datetime_utils.py",
            set(),
        ),
        (
            "BE-TZ-2",
            re.compile(r"\bdatetime\.now\s*\(\s*\)"),
            "Cấm dùng datetime.now() không có timezone — hãy truyền timezone.utc",
            set(),
        ),
        (
            "BE-TZ-3",
            re.compile(r"timedelta\s*\(\s*hours\s*=\s*7\s*\)"),
            "Cấm hardcode timedelta(hours=7) ngoài core/utils/datetime_utils.py",
            {"core/utils/datetime_utils.py"},
        ),
        (
            "BE-DBG-1",
            re.compile(r"\b(breakpoint\s*\(|pdb\.set_trace\s*\(|ipdb\.set_trace\s*\()"),
            "Phát hiện debugger (breakpoint/pdb) còn sót lại",
            set(),
        ),
        (
            "BE-EXC-1",
            re.compile(r"^\s*except\s*:"),
            "Cấm bare `except:` — hãy bắt Exception cụ thể",
            set(),
        ),
    ]

    for rel_dir in BACKEND_DIRS:
        base = ROOT / rel_dir
        if not base.is_dir():
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
            for fn in filenames:
                if not fn.endswith(".py"):
                    continue
                fp = Path(dirpath) / fn
                rel = fp.relative_to(ROOT).as_posix()
                text = fp.read_text(encoding="utf-8", errors="ignore")
                for lineno, line in enumerate(text.splitlines(), 1):
                    stripped = line.lstrip()
                    if stripped.startswith("#"):
                        continue
                    for code, pat, msg, allowlist in rules:
                        if rel in allowlist:
                            continue
                        if pat.search(line):
                            errors.append(f"[{code}] {rel}:{lineno}: {msg}")
    return errors


def check_frontend_dependencies() -> list[str]:
    errors: list[str] = []
    pkg_path = WEB_ROOT / "package.json"
    if not pkg_path.is_file():
        return errors

    pkg = json.loads(pkg_path.read_text(encoding="utf-8"))
    deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}

    # 1. react-markdown >= 10 requires remark-math >= 6 and rehype-katex >= 7
    rm_major = parse_major(deps.get("react-markdown", ""))
    math_major = parse_major(deps.get("remark-math", ""))
    katex_major = parse_major(deps.get("rehype-katex", ""))

    if rm_major is not None and rm_major >= 10:
        if math_major is not None and math_major < 6:
            errors.append(
                f"[FE-DEP-1] apps/web/package.json: react-markdown@{deps['react-markdown']} "
                f"yêu cầu remark-math >= 6.x (hiện tại: {deps['remark-math']}) để render LaTeX."
            )
        if katex_major is not None and katex_major < 7:
            errors.append(
                f"[FE-DEP-2] apps/web/package.json: react-markdown@{deps['react-markdown']} "
                f"yêu cầu rehype-katex >= 7.x (hiện tại: {deps['rehype-katex']}) để render KaTeX."
            )

    # Also verify installed node_modules versions if present
    for pkg_name, min_major in (("remark-math", 6), ("rehype-katex", 7)):
        installed_pkg = WEB_ROOT / "node_modules" / pkg_name / "package.json"
        if installed_pkg.is_file():
            inst_ver = json.loads(installed_pkg.read_text(encoding="utf-8")).get("version", "")
            inst_major = parse_major(inst_ver)
            if inst_major is not None and inst_major < min_major:
                errors.append(
                    f"[FE-DEP-3] apps/web/node_modules/{pkg_name} đang ở bản {inst_ver} (< {min_major}.x). "
                    f"Hãy chạy `npm --prefix apps/web install`."
                )

    # 2. Prevent duplicate Tailwind animate packages
    if "tailwindcss-animate" in deps and "tw-animate-css" in deps:
        errors.append(
            "[FE-DEP-4] apps/web/package.json: Không cài song song `tailwindcss-animate` và `tw-animate-css`."
        )

    return errors


def check_frontend() -> list[str]:
    errors = check_frontend_dependencies()
    if not WEB_ROOT.is_dir():
        return errors

    any_pat = re.compile(r"(:\s*any\b|\bas\s+any\b|<any>|Array<any>|Record<[^,>]+,\s*any>)")
    local_storage_pat = re.compile(r"\blocalStorage\.")
    console_log_pat = re.compile(r"\bconsole\.log\s*\(")
    date_locale_pat = re.compile(r"\.(toLocaleDateString|toLocaleTimeString)\s*\(")
    date_tz_locale_pat = re.compile(r"\.toLocaleString\s*\([^)]*(timeZone|Asia/)")
    legacy_tz_pat = re.compile(r"(\bparseICT\b|\+07:00)")
    dangerous_html_pat = re.compile(r"\bdangerouslySetInnerHTML\b")

    for dirpath, dirnames, filenames in os.walk(WEB_ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            if not fn.endswith((".ts", ".tsx")):
                continue
            fp = Path(dirpath) / fn
            rel = fp.relative_to(WEB_ROOT).as_posix()

            if rel == "types/api.generated.d.ts":
                continue

            is_test = rel.startswith("tests/") or ".spec." in fn or ".test." in fn
            text = fp.read_text(encoding="utf-8", errors="ignore")

            for lineno, line in enumerate(text.splitlines(), 1):
                stripped = line.lstrip()
                if stripped.startswith("//") or stripped.startswith("*"):
                    continue

                if any_pat.search(line):
                    errors.append(
                        f"[FE-ANY] apps/web/{rel}:{lineno}: Cấm dùng `any` — hãy khai báo kiểu cụ thể hoặc `unknown`."
                    )

                if not is_test and rel != "lib/storage.ts" and local_storage_pat.search(line):
                    errors.append(
                        f"[FE-STORAGE] apps/web/{rel}:{lineno}: Cấm gọi `localStorage` trực tiếp — hãy dùng helper trong `@/lib/storage`."
                    )

                if not is_test and console_log_pat.search(line):
                    errors.append(
                        f"[FE-LOG] apps/web/{rel}:{lineno}: Xóa `console.log` trước khi commit (chỉ giữ `console.warn`/`console.error` nếu thực sự cần)."
                    )

                if not is_test and rel != "lib/datetime.ts":
                    if date_locale_pat.search(line) or date_tz_locale_pat.search(line):
                        errors.append(
                            f"[FE-TZ-1] apps/web/{rel}:{lineno}: Cấm format ngày/giờ thủ công — hãy dùng `formatDateTime`/`formatDate`/`formatTime` trong `@/lib/datetime`."
                        )
                    if legacy_tz_pat.search(line):
                        errors.append(
                            f"[FE-TZ-2] apps/web/{rel}:{lineno}: Cấm `parseICT` hoặc hardcode `+07:00` — hãy dùng `parseServerDate` trong `@/lib/datetime`."
                        )

                if not is_test and rel not in DANGEROUS_HTML_ALLOWLIST and dangerous_html_pat.search(line):
                    errors.append(
                        f"[FE-XSS] apps/web/{rel}:{lineno}: Phát hiện `dangerouslySetInnerHTML` ngoài danh sách được kiểm duyệt. Hãy sanitize bằng DOMPurify và review trước khi allowlist."
                    )

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="DUT AI Quiz pre-commit guardrails")
    parser.add_argument(
        "--scope",
        choices=("all", "backend", "frontend"),
        default="all",
        help="Phạm vi kiểm tra",
    )
    args = parser.parse_args()

    errors: list[str] = []
    errors.extend(check_staged_filenames())

    if args.scope in ("all", "backend"):
        errors.extend(check_backend())
    if args.scope in ("all", "frontend"):
        errors.extend(check_frontend())

    if errors:
        print(f"Phát hiện {len(errors)} vi phạm rule chất lượng:\n", file=sys.stderr)
        for err in errors[:50]:
            print(f"  - {err}", file=sys.stderr)
        if len(errors) > 50:
            print(f"  ... và {len(errors) - 50} lỗi khác.", file=sys.stderr)
        return 1

    print(f"OK: Toàn bộ project guardrails ({args.scope}) đạt chuẩn.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
