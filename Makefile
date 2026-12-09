.PHONY: setup lint typecheck test eval run up down seed demo

setup:
	pip install -r apps/api/requirements-dev.txt
	cd apps/web && npm install

lint:
	ruff check apps/api/kavach apps/api/tests eval

typecheck:
	mypy apps/api/kavach

test:
	pytest

eval:
	python eval/run_eval.py

run:
	uvicorn kavach.main:app --app-dir apps/api --host 127.0.0.1 --port 8000 --reload

up:
	docker compose up --build -d

down:
	docker compose down

seed:
	python -m kavach.db.seed

demo:
	python eval/run_eval.py --demo
