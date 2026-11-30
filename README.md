# dut-ai-quiz

Monorepo theo kiến trúc 3 lớp **Modular Monolith** (`core/` + `modules/` + `apps/`) gồm **FastAPI** (`apps/api`), 4 **ARQ Workers** (`apps/worker/*`), và **Next.js** (`apps/web`). Tài liệu: [docs/README.md](docs/README.md).

## Cấu trúc thư mục

- `core/`: Hạ tầng dùng chung domain-agnostic (`config/`, `database/`, `security/`, `storage/`, `cache/`, `events/`, `exceptions/`, `http/`, `ai/`, `utils/`).
- `modules/`: 10 domain module độc lập (`identity`, `learning`, `question_bank`, `pdf_import`, `homework`, `hackathon`, `assessment`, `gamification`, `comment`, `media`), mỗi module tự quản lý `domain/`, `application/`, `infrastructure/`, và `di.py`.
- `apps/api`: Thin FastAPI HTTP delivery layer (`main.py`, `di.py`, `deps.py`, `abac.py`, `exceptions.py`, `routers/`, `schemas/`).
- `apps/worker`: 4 ARQ worker entrypoints độc lập (`evaluate_homework`, `hackathon`, `lesson_index`, `pdf_import`), chỉ phụ thuộc vào `core/` và `modules/`.
- `apps/web`: Frontend Next.js.
- `migrations/` & `alembic.ini`: Cấu hình Alembic thống nhất ở root repo.
- `tests/`: Bộ test thống nhất (`test_architecture_boundaries.py`, `tests/core/`, `tests/modules/`, `tests/api/`, `tests/workers/`).

## Yêu cầu

- Docker (PostgreSQL / Redis)
- Python 3.12+ & `uv`
- Node.js 20+

## Chạy nhanh (local)

1. Copy env:

   ```bash
   cp .env.example .env
   ```

   Chỉnh `DATABASE_URL` nếu cần.

2. Khởi động Postgres:

   ```bash
   docker compose up -d postgres redis
   ```

3. Backend (UV từ root repo):

   ```bash
   uv sync --all-extras --group dev
   uv run alembic upgrade head
   uv run uvicorn apps.api.main:app --reload --host 0.0.0.0 --port 8000
   ```

   Hoặc chạy từng worker bằng `Makefile`:

   ```bash
   make worker-evaluate-homework
   make worker-hackathon
   make worker-lesson-index
   make worker-pdf-import
   ```

4. Kiểm thử kiến trúc & unit tests:

   ```bash
   uv run pytest tests/
   ```

5. Frontend (terminal khác):

   ```bash
   cd apps/web
   npm install
   npm run dev
   ```

- API: http://localhost:8000  
- API docs: http://localhost:8000/docs  
- Web: http://localhost:3000  

## Auth

Ứng dụng quiz không có form đăng nhập: đăng nhập qua **manage** (`MANAGE_BASE_URL`), cookie `Domain=.dutai.site` gửi kèm request tới API quiz. Dev có thể dùng `AUTH_DEV_BYPASS=true` (xem `.env.example`).

## Code Quality & Pre-commit Hooks

Dự án đã tích hợp Git Pre-commit Hook để tự động kiểm tra chất lượng code của tất cả các module trước khi `git commit`:

1. **Kích hoạt hook (chỉ cần chạy 1 lần)**:
   ```bash
   make hooks-install
   # hoặc: bash scripts/setup-hooks.sh
   ```

2. **Chạy kiểm tra thủ công**:
   - Kiểm tra toàn diện mọi module: `make check`
   - Linting (Python + Web): `make lint`
   - Tự động sửa lỗi lint: `make lint-fix`
   - Kiểm tra kiểu dữ liệu frontend TypeScript: `make type-check`

## Tham chiếu UI

[reference/frontend-quizz-app](reference/frontend-quizz-app) — chỉ tham khảo; luồng dữ liệu thật qua REST `/api/v1`.

