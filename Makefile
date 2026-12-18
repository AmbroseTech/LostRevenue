.PHONY: up down rebuild logs test test-backend test-frontend migrate backup health ai-up

up:
	docker compose up -d --build

down:
	docker compose down

rebuild:
	docker compose build --no-cache && docker compose up -d

logs:
	docker compose logs -f

ai-up:
	docker compose --profile ai up -d --build

migrate:
	docker compose exec backend alembic upgrade head

test: test-backend test-frontend

test-backend:
	cd backend && .venv/bin/pytest -v

test-frontend:
	cd frontend && npm test

backup:
	./infrastructure/scripts/backup.sh

health:
	curl -fsS http://localhost:8080/health && echo ""
