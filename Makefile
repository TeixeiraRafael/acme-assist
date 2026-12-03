# Everything runs in Docker; no host Python or Node toolchain is needed.
.PHONY: up down logs images test test-backend test-toolbox test-frontend token

BACKEND_TEST_IMAGE := acme-assist-backend-test
WEB_TEST_IMAGE := acme-assist-web-test
LOGIN ?= alice
LOGIN_PASSWORD ?= alice

up:
	docker compose up -d --build

down:
	docker compose down

logs:
	docker compose logs -f backend

images:
	docker build -f backend/Dockerfile.test -t $(BACKEND_TEST_IMAGE) backend
	docker build -t $(WEB_TEST_IMAGE) web

test: test-backend test-toolbox test-frontend

test-backend:
	docker run --rm -v "$(CURDIR)/backend:/app" -w /app $(BACKEND_TEST_IMAGE) \
		sh -c 'ruff check app tests && mypy app && python -m pytest -q'

test-toolbox:
	docker run --rm -v "$(CURDIR)/toolbox:/toolbox:ro" -v "$(CURDIR)/stubs:/stubs:ro" \
		python:3.12-slim sh -c 'cd /toolbox && python -m unittest -v && cd /stubs && python -m unittest -v'

test-frontend:
	docker run --rm -v "$(CURDIR)/web/src:/app/src" $(WEB_TEST_IMAGE) \
		sh -c 'pnpm exec tsc --noEmit && pnpm exec vitest run'

# Print an access token for LOGIN (default alice) via the password grant.
token:
	@curl -s -X POST http://localhost:8082/realms/acme/protocol/openid-connect/token \
		-d grant_type=password -d client_id=acme-assist-web \
		--data-urlencode "username=$(LOGIN)" --data-urlencode "password=$(LOGIN_PASSWORD)" \
		| python3 -c 'import json,sys; print(json.load(sys.stdin)["access_token"])'
