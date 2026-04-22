# AI-Driven Automated Root Cause Analysis (RCA) System

## Stack
- **Frontend**: React + Vite + Lucide icons
- **Backend**: FastAPI (async) + Python 3.11+
- **Database**: PostgreSQL 16 via SQLAlchemy (asyncpg)
- **AI Engine**: OpenAI GPT-4o with JSON-mode response

---

## Quick Start (Docker)

```bash
# 1. Clone and set your API key
echo "OPENAI_API_KEY=sk-..." > .env

# 2. Launch everything
docker compose up --build

# Frontend → http://localhost:5173
# Backend  → http://localhost:8000
# API Docs → http://localhost:8000/docs
```

## Local Dev (without Docker)

### Backend
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Create PostgreSQL DB
createdb rca_db
createuser rca_user -P   # password: rca_pass

export DATABASE_URL="postgresql+asyncpg://rca_user:rca_pass@localhost:5432/rca_db"
export OPENAI_API_KEY="sk-..."

uvicorn main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
echo "VITE_API_URL=http://localhost:8000/api" > .env
npm run dev
```

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/incidents/` | Create incident (auto-triggers RCA) |
| GET | `/api/incidents/` | List incidents (filter by severity/status) |
| GET | `/api/incidents/dashboard` | Aggregated stats for dashboard |
| GET | `/api/incidents/{id}` | Get incident with RCA analyses |
| PATCH | `/api/incidents/{id}` | Update status / resolve incident |
| DELETE | `/api/incidents/{id}` | Delete incident |
| POST | `/api/analysis/trigger` | Re-run RCA for existing incident |
| POST | `/api/analysis/manual` | Ad-hoc RCA from raw logs |
| PATCH | `/api/analysis/{id}/verify` | Mark RCA as human-verified |
| POST | `/api/metrics/` | Ingest metrics snapshot |
| GET | `/api/metrics/` | Query metrics history |

---

## How It Works

```
1. Alert fires (PagerDuty / manual)
        ↓
2. POST /api/incidents/ with error_logs + metrics
        ↓
3. FastAPI background task picks it up
        ↓
4. GPT-4o receives: service name, error logs,
   stack trace, CPU/RAM/disk/latency metrics
        ↓
5. GPT-4o returns structured JSON:
   - root_cause (paragraph)
   - contributing_factors (list)
   - immediate_actions (prioritized steps)
   - long_term_fixes (architectural recs)
   - affected_components (service names)
   - confidence_score (0.0–1.0)
        ↓
6. RCAAnalysis saved to PostgreSQL
        ↓
7. React dashboard shows engineer the full report
   with confidence score, action items, MTTR tracking
```

## Environment Variables

| Variable | Description |
|----------|-------------|
| `OPENAI_API_KEY` | Your OpenAI API key (required) |
| `DATABASE_URL` | PostgreSQL asyncpg connection string |

## Database Schema

- **incidents** — incident records with severity, status, logs, metrics snapshot
- **rca_analyses** — GPT-4o analysis results linked to incidents
- **metrics_snapshots** — time-series metrics per service

## Key Design Decisions

- **Background tasks** — RCA runs in a FastAPI BackgroundTask so the POST returns immediately (no 3s wait)
- **JSON mode** — GPT-4o's `response_format: json_object` guarantees parseable output
- **Async SQLAlchemy** — fully async stack with asyncpg for high throughput
- **MTTR auto-calc** — when you PATCH status to `resolved`, MTTR is computed automatically
