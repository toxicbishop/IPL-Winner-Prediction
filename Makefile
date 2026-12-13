.DEFAULT_GOAL := help

BACKEND_PORT  ?= 8000
FRONTEND_PORT ?= 3000
MLFLOW_PORT   ?= 5001

ifeq ($(OS),Windows_NT)
  SYS_PYTHON ?= python
  VENV_PY    := .venv/Scripts/python.exe
  NPM        := npm.cmd
else
  SYS_PYTHON ?= python3
  VENV_PY    := .venv/bin/python
  NPM        := npm
endif

PYTHON := $(if $(wildcard $(VENV_PY)),$(VENV_PY),$(SYS_PYTHON))

.PHONY: help setup install demo backend frontend mlflow pipeline test lint build docker-up docker-down clean

help:
	@"$(PYTHON)" -c "print('IPL Winner Prediction - Available Make Targets:\n  make install      Create .venv and install Python + Node dependencies\n  make setup        Alias for make install\n  make demo         Run all local services (FastAPI :$(BACKEND_PORT), Vite :$(FRONTEND_PORT), MLflow :$(MLFLOW_PORT))\n  make backend      Run only the FastAPI backend server (port $(BACKEND_PORT))\n  make frontend     Run only the React + Vite frontend dev server (port $(FRONTEND_PORT))\n  make mlflow       Run only the MLflow Tracking UI (port $(MLFLOW_PORT))\n  make pipeline     Run the ML pipeline end-to-end with sanity check\n  make test         Run backend pytest suite\n  make lint         Run backend ruff linter\n  make build        Build production frontend bundle (dist/)\n  make docker-up    Build and start all Docker Compose services\n  make docker-down  Stop Docker Compose services\n  make clean        Remove build artifacts and test caches')"

setup: install

install:
	"$(SYS_PYTHON)" -c "import os, subprocess, sys; os.path.exists('.venv') or subprocess.check_call([sys.executable, '-m', 'venv', '.venv'])"
	"$(VENV_PY)" -m pip install --upgrade pip
	"$(VENV_PY)" -m pip install -r server/requirements.txt
	"$(VENV_PY)" -m pip install -e ./server --no-deps
	"$(VENV_PY)" -m pip install pytest httpx ruff
	$(NPM) install

demo:
	"$(PYTHON)" server/scripts/run_demo.py --api-port $(BACKEND_PORT) --web-port $(FRONTEND_PORT) --mlflow-port $(MLFLOW_PORT)

backend:
	"$(PYTHON)" -c "import subprocess, sys; sys.exit(subprocess.call([sys.executable, '-m', 'uvicorn', 'server:app', '--host', '0.0.0.0', '--port', '$(BACKEND_PORT)', '--reload'], cwd='server'))"

frontend:
	$(NPM) run dev -- --port $(FRONTEND_PORT)

mlflow:
	"$(PYTHON)" -c "import os, pathlib, subprocess, sys; env=os.environ.copy(); env['MLFLOW_ALLOW_FILE_STORE']='true'; uri=pathlib.Path('server/outputs/mlflow').resolve().as_uri(); sys.exit(subprocess.call([sys.executable, '-m', 'mlflow', 'ui', '--backend-store-uri', uri, '--host', '127.0.0.1', '--port', '$(MLFLOW_PORT)'], env=env))"

pipeline:
	"$(PYTHON)" -c "import subprocess, sys; sys.exit(subprocess.call([sys.executable, 'main.py', '--mode', 'all', '--sanity-check'], cwd='server'))"

test:
	"$(PYTHON)" -c "import subprocess, sys; sys.exit(subprocess.call([sys.executable, '-m', 'pytest', '-q'], cwd='server'))"

lint:
	"$(PYTHON)" -c "import subprocess, sys; sys.exit(subprocess.call([sys.executable, '-m', 'ruff', 'check', '.'], cwd='server'))"

build:
	$(NPM) run build

docker-up:
	docker compose up --build

docker-down:
	docker compose down

clean:
	"$(PYTHON)" -c "import pathlib, shutil; [shutil.rmtree(p, ignore_errors=True) for p in ('dist', '.pytest_cache', 'server/.pytest_cache', 'server/ipl_winner_prediction.egg-info') if pathlib.Path(p).exists()]"
