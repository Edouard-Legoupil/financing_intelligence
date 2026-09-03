PYTHON ?= python3
PIP ?= pip3
PY_SRC := src tests
WEB_DIR := apps/web

.PHONY: help install dev-install test lint typecheck format seed migrate openapi run-api run-worker run-mcp web-install web-build web-typecheck

help:
	@echo "Targets:"
	@echo "  install      Install runtime dependencies"
	@echo "  dev-install  Install runtime + dev dependencies"
	@echo "  test         Run the test suite"
	@echo "  lint         Run ruff"
	@echo "  typecheck    Run Python (mypy) and frontend (tsc) type checks"
	@echo "  format       Format with ruff"
	@echo "  seed         Seed local data and process a fixture document"
	@echo "  migrate      Apply Alembic migrations"
	@echo "  openapi      Generate the OpenAPI artifact"
	@echo "  web-install  Install the frontend npm dependencies"
	@echo "  web-build    Type-check and build the frontend into apps/web/dist"
	@echo "  web-typecheck Type-check the frontend (tsc --noEmit)"
	@echo "  run-api      Build the frontend, then run the FastAPI server (serves the UI at /)"
	@echo "  run-worker   Run one pending processing run"
	@echo "  run-mcp      Run the standalone MCP adapter"

install:
	$(PIP) install -e .

dev-install:
	$(PIP) install -e ".[dev]"

test:
	PYTHONPATH=src $(PYTHON) -m pytest

lint:
	ruff check $(PY_SRC)

typecheck: web-typecheck
	mypy src

format:
	ruff format $(PY_SRC)
	ruff check --fix $(PY_SRC)

seed:
	$(PYTHON) scripts/seed.py

migrate:
	alembic upgrade head

openapi:
	PYTHONPATH=src $(PYTHON) -c "import json; from financing_intelligence.api.app import app; open('data/openapi.json','w').write(json.dumps(app.openapi(), indent=2))"

web-install:
	npm --prefix $(WEB_DIR) install

web-build: web-install
	npm --prefix $(WEB_DIR) run build

web-typecheck: web-install
	npm --prefix $(WEB_DIR) run typecheck

run-api: web-build
	PYTHONPATH=src uvicorn financing_intelligence.api.app:app --reload

run-worker:
	$(PYTHON) apps/workers/main.py

run-mcp:
	$(PYTHON) apps/mcp-server/main.py
