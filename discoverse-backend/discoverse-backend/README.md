# Discoverse AI — Backend

Production backend for **Discoverse AI** by Rhinoes Innovation Labs.
FastAPI + multi-agent orchestrator + Playwright + Docker sandbox + Weaviate + Redis + Postgres.

## Architecture

```
┌──────────────────────────────────────────────────────────────┐
│  Frontend (Lovable / TanStack Start)                          │
│        │  HTTPS + SSE (JWT bearer)                            │
│        ▼                                                      │
│  FastAPI  ──► Orchestrator ──► Agent (Research|Builder|       │
│                                       Analyst|Assistant)      │
│                    │                                          │
│            ┌───────┼───────────┬─────────────┬──────────────┐ │
│            ▼       ▼           ▼             ▼              ▼ │
│         LLM      Browser    Sandbox       Memory        Artifact
│        Router   (Playwright) (Docker)   (Redis+Weaviate)  (PDF/CSV/
│        OpenAI                                              chart)│
│        Gemini                                                   │
│        Claude                                                   │
└──────────────────────────────────────────────────────────────┘
        │                                                         
        ▼                                                         
   Postgres (users, conversations, messages, memories, artifacts)
```

## Quick start (local)

```bash
cp .env.example .env
# edit .env: set OPENAI_API_KEY and/or GOOGLE_API_KEY, JWT_SECRET
docker compose up --build
# API:        http://localhost:8000/docs
# Grafana:    http://localhost:3001 (admin / admin)
# Prometheus: http://localhost:9090
```

Test it:

```bash
# 1. Sign up
curl -X POST localhost:8000/api/auth/signup \
  -H "Content-Type: application/json" \
  -d '{"email":"you@example.com","password":"hunter22"}'
# → returns access_token

# 2. Stream a chat
curl -N -X POST localhost:8000/api/chat/stream \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"message":"Research the EV market and create a report","agent":"auto"}'
```

## Deploy to Render

See **[DEPLOY.md](./DEPLOY.md)** — step-by-step guide with screenshots-worth-of-detail.

## Project layout

```
app/
  main.py              FastAPI entrypoint
  core/                config, logging, JWT, LLM router
  agents/              Research / Builder / Analyst / Assistant + orchestrator
  tools/               browser (Playwright), sandbox (Docker), artifacts
  memory/              working (Redis), longterm (Weaviate)
  models/db.py         SQLAlchemy models + async session
  api/                 auth, chat (SSE), conversations, artifacts
docker/                Prometheus config
Dockerfile             Production image (Playwright + chromium)
docker-compose.yml     Local dev stack (api + pg + redis + weaviate + obs)
render.yaml            Render Blueprint
.env.example           All environment variables documented
```

## Environment variables

All variables live in `.env` (local) or Render env vars (prod). See `.env.example` for the full list.
Required for production: `JWT_SECRET`, `DATABASE_URL`, `REDIS_URL`, `WEAVIATE_URL`, and at least one of `OPENAI_API_KEY` / `GOOGLE_API_KEY` / `ANTHROPIC_API_KEY`.

## Frontend integration

Point your Lovable frontend `useChatStream` at `https://YOUR-RENDER-URL/api/chat/stream` and
attach the JWT from `/api/auth/login` as `Authorization: Bearer ...`.
The SSE event stream is identical to the current Lovable Edge function: `meta`, `plan`, `step`, `tool`, `delta`, `artifact`, `done`, `error`.

## License

MIT — Rhinoes Innovation Labs.
