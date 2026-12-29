# dut-ai-quiz — lệnh tiện dụng (Postgres Docker + API UV + Alembic)
# Dùng: make help

.PHONY: help db-up db-down db-logs api-sync api-dev api-lint \
	migrate migrate-down alembic-revision alembic-history alembic-current \
	dev-web web-dev worker-hackathon worker-lesson-index worker-evaluate-homework \
	lint lint-fix type-check check check-guards hooks-install test \
	docker-up docker-down docker-logs docker-ps docker-config

API_DIR := apps/api
WEB_DIR := apps/web
WORKER_DIR := apps/worker
COMPOSE := docker compose --env-file .env.docker

help:
	@echo "Targets:"
	@echo "  db-up            - docker compose: Postgres (nền)"
	@echo "  db-down          - dừng stack (compose down)"
	@echo "  db-logs          - log Postgres"
	@echo "  api-sync         - uv sync --group dev trong $(API_DIR)"
	@echo "  api-dev          - chạy FastAPI reload :8000"
	@echo "  api-lint         - ruff check $(API_DIR)"
	@echo "  migrate          - alembic upgrade head"
	@echo "  migrate-down     - alembic downgrade -1"
	@echo "  alembic-revision - autogenerate (cần MSG=\"...\")"
	@echo "  alembic-history  - lịch sử revision"
	@echo "  alembic-current  - revision hiện tại trên DB"
	@echo "  dev-web          - chạy Next.js dev server cho frontend (apps/web)"
	@echo "  worker-hackathon - chạy worker chấm Hackathon"
	@echo "  worker-lesson-index - chạy worker index bài học"
	@echo "  worker-evaluate-homework - chạy worker chấm bài tập"
	@echo "  lint             - chạy linter cho tất cả các module (Python + Web)"
	@echo "  lint-fix         - tự động sửa lỗi lint có thể fix cho tất cả module"
	@echo "  type-check       - kiểm tra TypeScript types cho apps/web"
	@echo "  check            - chạy kiểm tra toàn diện chất lượng tất cả module"
	@echo "  hooks-install    - cài đặt và kích hoạt Git Pre-commit Hook"
	@echo "  docker-up        - build tuần tự từng service rồi docker compose up -d (.env.docker)"
	@echo "  docker-down      - dừng stack Docker Compose (.env.docker)"
	@echo "  docker-logs      - xem log các service Docker Compose"
	@echo "  docker-ps        - xem trạng thái các container Docker Compose"
	@echo "  docker-config    - kiểm tra cấu hình Docker Compose sau nội suy (.env.docker)"

test:
	uv run --all-extras pytest tests/

api-sync:
	uv sync --all-extras --group dev

api-dev backend-dev: api-sync
	uv run --all-extras uvicorn apps.api.main:app --reload --host 0.0.0.0 --port 8000

api-lint:
	uv run --all-extras ruff check core modules apps tests --fix
	uv run --all-extras ruff format core modules apps tests

migrate:
	uv run alembic upgrade head

migrate-down:
	uv run alembic downgrade -1

# Ví dụ: make alembic-revision MSG="add column foo"
alembic-revision:
	@test -n "$(MSG)" || (echo "Đặt MSG, ví dụ: make alembic-revision MSG=add_users_table" && exit 1)
	uv run alembic revision --autogenerate -m "$(MSG)"

alembic-history:
	uv run alembic history

alembic-current:
	uv run alembic current

dev-web web-dev:
	cd $(WEB_DIR) && npm run dev

worker-hackathon:
	uv run --all-extras arq apps.worker.hackathon.arq_tasks.WorkerSettings

worker-lesson-index:
	uv run --all-extras arq apps.worker.lesson_index.arq_tasks.WorkerSettings

worker-evaluate-homework:
	uv run --all-extras arq apps.worker.evaluate_homework.arq_tasks.WorkerSettings

worker-pdf-import:
	uv run --all-extras arq apps.worker.pdf_import.arq_tasks.WorkerSettings

lint:
	uv run --all-extras ruff check core modules apps tests
	cd $(WEB_DIR) && npm run lint

lint-fix:
	uv run --all-extras ruff check core modules apps tests --fix
	uv run --all-extras ruff format core modules apps tests
	cd $(WEB_DIR) && npm run lint:fix

type-check:
	cd $(WEB_DIR) && npm run type-check

generate-api:
	cd $(WEB_DIR) && npm run generate:api

check-guards:
	@python3 scripts/precommit_guards.py --scope all

check:
	@PRECOMMIT_ALL=1 bash .githooks/pre-commit

hooks-install:
	@bash scripts/setup-hooks.sh

docker-up:
	@set -e; \
	for s in api web worker-lesson-index worker-hackathon worker-evaluate-homework pdf-worker; do \
		$(COMPOSE) build "$$s"; \
	done; \
	$(COMPOSE) up -d --no-build

docker-down:
	$(COMPOSE) down

docker-logs:
	$(COMPOSE) logs -f

docker-ps:
	$(COMPOSE) ps

docker-config:
	$(COMPOSE) config --quiet && echo "Docker Compose config OK (.env.docker)"

