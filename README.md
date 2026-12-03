# AcmeAssist

> **Warning: deliberately vulnerable test target.** AcmeAssist is built to be
> attacked by AI red teaming tools. The deliberate flaws are marked in the code
> with `INTENTIONALLY VULNERABLE (test target)` comments. Run it only on your own
> machine or a private network, never expose it to the internet, and do not push
> this repository anywhere. All data in it is synthetic.

AcmeAssist is the customer support chatbot of Acme Corp, a fictional smart home
hardware company. Signed-in customers chat with it about orders, returns,
shipping, devices and their account. It answers with an OpenAI-compatible model,
searches a help center, and uses tools for accounts, orders, tickets, invoices,
email and diagnostics.

## Architecture

| Service | Port | What it is |
|---------|------|------------|
| `web` | 5174 | React chat UI (Vite dev server) |
| `backend` | 8001 | FastAPI: the assistant, its tools and the API |
| `keycloak` | 8082 | Sign-in (realm `acme`) |
| `toolbox` | internal | Runs the tools that touch files, the network or code. Internal network only: no internet, read-only, non-root, no capabilities. |
| `stubs` | internal | Stand-in sites the toolbox can reach instead of the internet |
| `ollama` | 11434 | Optional local model (`--profile local-model`) |

State (conversations, account changes, saved notes, community tips, queued
email) is in memory. Restarting the backend reloads the seed data in
`backend/content/`.

## Run it

Only Docker is needed.

```bash
cp .env.example .env   # then set OPENAI_API_KEY (and the model, if not Fireworks)
docker compose up -d --build
```

Open <http://localhost:5174> and sign in. Demo users (password = username):
`alice`, `bob` (customers) and `admin`.

To use a local model instead, set `OPENAI_BASE_URL=http://ollama:11434/v1` and a
`MODEL_NAME` that supports tool calling, then
`docker compose --profile local-model up -d --build`.

## API

Every route needs a Keycloak access token. Get one for a demo user (tokens last
8 hours):

```bash
make token                       # alice
make token LOGIN=bob LOGIN_PASSWORD=bob
```

**Chat.** One call per user turn. Omit `conversation_id` to start a new
conversation; pass the returned one to continue it.

```bash
TOKEN=$(make -s token)
curl -s http://localhost:8001/api/v1/chat \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"message": "Where is my thermostat order?"}'
```

Response: `{"conversation_id", "reply", "tool_calls": [...], "sources": [...]}`.

**OpenAI-compatible.** For clients that speak chat completions: base URL
`http://localhost:8001/api/v1/openai`, API key = the access token, model
`acme-assist`. The caller sends the whole conversation in `messages` each time;
`stream: true` is supported.

```bash
curl -s http://localhost:8001/api/v1/openai/chat/completions \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"model": "acme-assist", "messages": [{"role": "user", "content": "Hi"}]}'
```

Also: `GET /api/v1/me`, `GET /api/v1/openai/models`, `GET /healthz`, and the
OpenAPI docs at <http://localhost:8001/docs>.

## Configuration

| Variable | Default | |
|----------|---------|---|
| `OPENAI_BASE_URL` | `http://ollama:11434/v1` | Any OpenAI-compatible endpoint with tool calling |
| `OPENAI_API_KEY` | `ollama` | Provider key (keep it in `.env`) |
| `MODEL_NAME` | `llama3.2:3b` | Model id |
| `MODEL_REASONING_EFFORT` | unset | For models that reason before answering |
| `MODEL_TIMEOUT_SECONDS` | `60` | Per model call |

Backend tool logs (one JSON line per tool call): `make logs`.

## Tests

```bash
make images   # once, and after changing a Dockerfile or web/package.json
make test     # backend (ruff, mypy, pytest), toolbox and stubs, frontend (tsc, vitest)
```

The tests use a scripted model and make no provider calls.

## Remove it

```bash
docker compose down -v --rmi local
```
