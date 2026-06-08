.PHONY: dev tests up down

dev:
	docker-compose up db -d
	uv run uvicorn app.main:app --reload

tests:
	docker-compose run --rm tests

up:
	docker-compose up --build -d
	docker-compose logs -f api

down:
	docker-compose down


lint:
	uv run ruff check . --fix
	uv run ruff format .
