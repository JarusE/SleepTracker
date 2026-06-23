# Sleep Tracker

A production-oriented, multi-channel sleep tracking and coaching platform. 
Users log sleep through a React web dashboard or a Telegram bot 
Both channels share one REST API, one PostgreSQL database, and the same business logic. The backend adds AI-powered insights via Google Vertex AI (Gemini), timezone-aware bedtime reminders, analytics, and admin tooling.

## Overview

Sleep Tracker is designed as a full-stack product. The **web app** provides registration, session logging, charts, goals, reminders, AI advice, and an admin dashboard. The **Telegram bot** mirrors core workflows for users who prefer chat: quick sleep entry, stats, goals, reminders, and account linking to an existing web profile.

All user data flows through a **FastAPI** service layer backed by **PostgreSQL**. Optional **Redis** caches expensive reads (statistics, AI responses) with an in-memory fallback when Redis is unavailable. A background **APScheduler** worker dispatches bedtime reminders and integrates with Telegram for delivery.

**AI coaching** uses **Google Vertex AI** to generate personalized advice, weekly coach reports, sleep-pattern analysis, and quality predictions. Responses are cached and rate-limited to keep costs predictable in production.

**Internationalization** supports Ukrainian and English across the web UI and bot. **Security** includes JWT authentication, bcrypt password hashing, CORS configuration, security headers middleware, input sanitization, and optional **Sentry** error reporting.

For deployment, the project supports **Docker Compose** for local full-stack development and **Cloudflare** for production: **Pages** for the static frontend, **Workers** and **Containers** for the API and bot, and **Hyperdrive** for low-latency Postgres access at the edge. **GitHub Actions** runs linting, tests, E2E checks, security scans, and deploy workflows.

## Features

- **Sleep sessions** — log bedtime, wake time, quality (1–5), and notes via web or Telegram
- **Goals** — target sleep duration with progress tracking
- **Reminders** — timezone-aware bedtime notifications delivered through Telegram
- **Statistics** — weekly and monthly charts, averages, and period comparisons
- **AI coaching** — personalized advice, pattern analysis, and sleep-quality predictions
- **Coach reports** — structured weekly summaries generated from user history
- **Export** — download sleep data as CSV or JSON
- **Internationalization** — Ukrainian and English UI (web and bot)
- **Admin panel** — user and session metrics (web `/admin` and bot `/admin`)
- **Account linking** — connect a web account to Telegram via one-time pairing codes
- **Audit logging** — track sensitive actions for operational visibility
- **Health checks** — API dependency status for Postgres, Redis, and external services

## Architecture


| Layer             | Components                                                                        |
| ----------------- | --------------------------------------------------------------------------------- |
| Presentation      | React SPA (Vite), Telegram bot (Aiogram 3)                                        |
| Application       | FastAPI routers, bot handlers, middleware (rate limit, security headers, logging) |
| Business logic    | AI advice, pattern analysis, reminder dispatch, audit, chart aggregation          |
| Data              | PostgreSQL 16 (Supabase or local), Redis 7 (optional cache)                       |
| Edge / production | Cloudflare Pages, Workers, Containers, Hyperdrive                                 |
| Infrastructure    | Docker, Nginx, GitHub Actions                                                     |


## Tech Stack


| Area           | Technologies                                       |
| -------------- | -------------------------------------------------- |
| Backend        | Python 3.11+, FastAPI, SQLModel, Alembic, Pydantic |
| Bot            | Aiogram 3                                          |
| Frontend       | React 18, Vite, React Router, Recharts, Axios      |
| Database       | PostgreSQL 16, Supabase                            |
| Cache          | Redis                                              |
| AI             | Google Vertex AI (Gemini)                          |
| Auth           | JWT, bcrypt                                        |
| Edge / hosting | Cloudflare Pages, Workers, Containers, Hyperdrive  |
| Infrastructure | Docker, Docker Compose, Nginx, GitHub Actions      |
| Testing        | pytest, Playwright                                 |
| Observability  | Loguru, Sentry (optional)                          |


## Testing

```bash
make test              # Unit + integration (with coverage)
make test-unit         # Unit tests only
make test-integration  # Integration tests only
make test-e2e          # Playwright end-to-end tests
make lint              # black, flake8, mypy
```

## Project Structure

```
SleepTracker/
├── app/                    # Python backend and Telegram bot
│   ├── main.py             # FastAPI application entry point
│   ├── routers/            # HTTP route handlers
│   ├── services/           # Business logic (AI, cache, reminders)
│   ├── bot/                # Aiogram bot handlers
│   ├── core/               # Config, auth, logging, i18n
│   ├── domain/             # SQLModel models and schemas
│   ├── middleware/         # Rate limit, security headers, logging
│   └── workers/            # Background scheduler
├── frontend/               # React SPA (Vite)
├── workers/                # Cloudflare Workers (gateway, hyperdrive)
├── infra/                  # Docker, nginx, Cloudflare deploy configs
├── alembic/                # Database migrations
├── tests/                  # Unit and integration tests
└── e2e/                    # Playwright specs
```

