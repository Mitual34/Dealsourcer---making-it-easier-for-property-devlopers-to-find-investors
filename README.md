# DealSourcer Backend

**Semi-autonomous AI platform for property-development deal sourcing** — it ingests
deal packs, scouts investors, scores leads, drafts outreach, and gates every message
through three risk layers before a human signs off.

> Making it easier for property developers to find investors.

---

## Features

- 🤖 **Agentic pipeline** — Scout → Enrich → Score → Risk Gates → Write → Human Review
- 🛡️ **3 risk gates** — Data Quality, Compliance (GDPR/FCA), Tone Authenticity
- 📋 **Quarantine system** — anything that fails a gate is held for human review
- 👥 **Review queue** — approve / reject AI-generated drafts before sending
- 📊 **Multi-tenant** — organisation-level data isolation via `org_id`
- 🔐 **RBAC** — Admin, Reviewer, Viewer roles with JWT auth
- 📝 **Audit logging** — full before/after history of every action

---

## Tech stack

| Layer        | Choice                                            |
|--------------|---------------------------------------------------|
| API          | FastAPI + Uvicorn                                 |
| ORM          | SQLAlchemy 2.0 (async)                            |
| Database     | PostgreSQL (asyncpg) — SQLite supported for tests |
| Background   | Celery + Redis                                    |
| Object store | S3 / MinIO (boto3)                                |
| Auth         | JWT (python-jose) + bcrypt (passlib)              |
| Migrations   | Alembic                                           |

---

## Project structure

```
.
├── app/
│   ├── main.py                # FastAPI app + router registration
│   ├── api/
│   │   ├── deps.py            # auth dependencies (get_current_user, RBAC)
│   │   └── v1/               # one router per domain (auth, deals, …, audit)
│   ├── core/                 # config, security, logging, exceptions
│   ├── db/                   # async engine + session
│   ├── models/               # SQLAlchemy ORM models
│   ├── schemas/              # Pydantic request/response models
│   ├── services/             # business logic (scout, enrich, score, gates, writer)
│   └── workers/              # Celery app + pipeline tasks
├── tests/                    # pytest suite
├── docker-compose.yml        # api, worker, postgres, redis, minio
├── Dockerfile
├── alembic.ini
├── requirements.txt
└── .env.example
```

---

## Quick start (Docker)

```bash
# 1. Configure environment
cp .env.example .env          # then edit JWT_SECRET and any secrets

# 2. Start the full stack (api + worker + postgres + redis + minio)
docker-compose up -d

# 3. Open the interactive API docs
# http://localhost:8000/docs
```

Tables are created automatically on API startup (`init_db`). Alembic is included
for proper migrations once the schema stabilises:

```bash
docker-compose exec api alembic upgrade head
```

---

## Local development (no Docker)

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Point DATABASE_URL at a running Postgres, then:
uvicorn app.main:app --reload
```

Run the tests:

```bash
pytest
```

---

## Pipeline at a glance

```
Upload deal pack ──► [Scout] ──► RG1 Data Quality ──► [Profiler/Enrich]
        └──► [Scorer] ──► RG2 Compliance ──► [Writer] ──► RG3 Tone ──► Human Review
```

Any gate failure routes the item to **Quarantine** instead of advancing. An admin
resolves quarantined items (approve → re-enter the flow, or reject → soft-delete).

---

## Core API endpoints

| Method | Path                                   | Role           |
|--------|----------------------------------------|----------------|
| POST   | `/api/v1/auth/register`                | public         |
| POST   | `/api/v1/auth/login`                   | public         |
| POST   | `/api/v1/deals/packs/upload`           | any user       |
| GET    | `/api/v1/deals/packs`                  | any user       |
| GET    | `/api/v1/investors/`                   | any user       |
| GET    | `/api/v1/scoring/results/{deal_id}`    | any user       |
| GET    | `/api/v1/outreach/review-queue`        | reviewer/admin |
| POST   | `/api/v1/outreach/review/{id}/approve` | reviewer/admin |
| GET    | `/api/v1/quarantine/`                  | admin          |
| POST   | `/api/v1/quarantine/{id}/resolve`      | admin          |
| GET    | `/api/v1/dashboard/stats`              | any user       |
| GET    | `/api/v1/audit/logs`                   | admin          |
| GET    | `/health`                              | public         |

---

## Status & known limitations

This is a working scaffold with **mock external integrations** — the scout, enricher,
scorer, and writer return realistic placeholder data rather than calling LinkedIn /
Companies House / an LLM. Swap the implementations in `app/services/` for production
providers. The Celery pipeline requires Redis + a worker; without them, uploads still
record a deal pack but background processing won't run.
