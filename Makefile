.PHONY: help install api web test build typecheck dev-db clean

help:
	@echo "make install     install python and node dependencies"
	@echo "make api         run the FastAPI service on :8000"
	@echo "make web         run the Next.js app on :3000"
	@echo "make test        run the python test suite"
	@echo "make typecheck   type-check the frontend"
	@echo "make build       production build of the frontend"
	@echo "make clean       remove build output and the local database"

install:
	python3 -m pip install -r api/requirements-dev.txt
	cd web && npm install

api:
	cd api && python3 -m uvicorn app.main:app --reload --port 8000

web:
	cd web && npm run dev

test:
	cd api && python3 -m pytest

typecheck:
	cd web && npm run typecheck

build:
	cd web && npm run build

clean:
	rm -rf web/.next api/data __pycache__ api/app/__pycache__ api/tests/__pycache__ .pytest_cache
