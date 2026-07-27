.PHONY: install test test-python test-web lint typecheck smoke

install:
	python -m pip install -r requirements.lock
	python -m pip install --no-deps -e .
	npm ci

test: test-python test-web

test-python:
	pytest

test-web:
	npm test

lint:
	ruff check .
	npm run lint

typecheck:
	mypy src

smoke:
	chronicle-guard build-bench --config configs/smoke.yaml
	chronicle-guard run --models configs/models.yaml

