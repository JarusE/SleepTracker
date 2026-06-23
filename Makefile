.PHONY: help install test lint format run migrate clean

help:
	@echo "Sleep Tracker - Development Commands"
	@echo ""
	@echo "  make install     - Install dependencies"
	@echo "  make test        - Run tests"
	@echo "  make lint        - Run linters"
	@echo "  make format      - Format code"
	@echo "  make run         - Run development server"
	@echo "  make migrate     - Run database migrations"
	@echo "  make clean       - Clean cache files"

install:
	pip install -r requirements.txt
	cd frontend && npm install

test:
	pytest tests/ -v --cov=app --cov-report=html

test-unit:
	pytest tests/unit/ -v

test-integration:
	pytest tests/integration/ -v

test-e2e:
	npx playwright test

test-all: test test-e2e

lint:
	black --check app/ tests/
	flake8 app/ tests/ --max-line-length=100
	mypy app/ --ignore-missing-imports

format:
	black app/ tests/
	isort app/ tests/

run:
	uvicorn app.main:app --reload --host 0.0.0.0 --port 8001

run-bot:
	python -m app.bot.main_bot

run-frontend:
	cd frontend && npm run dev

migrate:
	alembic upgrade head

migrate-create:
	alembic revision --autogenerate -m "$(msg)"

clean:
	find . -type d -name __pycache__ -exec rm -r {} +
	find . -type f -name "*.pyc" -delete
	find . -type d -name ".pytest_cache" -exec rm -r {} +
	find . -type d -name "htmlcov" -exec rm -r {} +
	rm -rf .coverage coverage.xml

docker-build:
	docker build -t sleep-tracker-backend:latest -f infra/docker/Dockerfile.backend .
	docker build -t sleep-tracker-bot:latest -f infra/docker/Dockerfile.bot .
	docker build -t sleep-tracker-frontend:latest -f infra/docker/Dockerfile.frontend .

docker-run:
	docker compose -f infra/docker/docker-compose.yml up -d

docker-stop:
	docker compose -f infra/docker/docker-compose.yml down

create-admin:
	python -m scripts.create_admin $(email) $(password)
