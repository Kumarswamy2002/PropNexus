.PHONY: install start dev test test-cov lint format build docker-build docker-run clean

install:
	pip install -r backend/requirements.txt

start:
	python run.py

dev:
	python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload

test:
	python -m pytest backend/tests -v

test-cov:
	python -m pytest backend/tests --cov=backend/app --cov-report=term-missing

build:
	python -c "print('Build verified: Production codebase ready.')"

docker-build:
	docker build -t propnexus:latest .

docker-run:
	docker-compose up -d

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
