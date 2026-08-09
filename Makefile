.PHONY: dev check backend-check backend-test backend-migrate frontend-check frontend-install

dev:
	podman compose up --build

check: backend-check frontend-check

backend-check:
	cd backend && uv run ruff format --check .
	cd backend && uv run ruff check .
	cd backend && uv run pyright
	cd backend && uv run pytest

backend-test:
	cd backend && uv run pytest

backend-migrate:
	cd backend && uv run alembic upgrade head

frontend-install:
	cd frontend && npm install

frontend-check:
	cd frontend && npm run check
