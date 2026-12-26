# PrivacyLens

**Know what's inside your apps.**

PrivacyLens is an Android privacy intelligence platform built to help users understand what Android apps declare they can access, why they might need those permissions, and what privacy findings deserve further investigation.

> **Phase 3 Status:** PrivacyLens now combines the **Phase 2 real Android APK Static Analyzer** (Androguard 4.1.4 in an isolated non-root worker) with a **Celery + Redis background job queue**, **Phase 3 Privacy Intelligence** (permission knowledge catalog, contextual purpose matching, deterministic risk & confidence engine, dual-mode grounded explanations), a global **Simple / Advanced Mode** toggle, and a **4-card Landing page analysis area**.
>
> **Strict Scope Boundary:** Phase 3 operates solely on manifest declarations, metadata completeness, and optional category/description context. **Phase 3 does NOT implement DEX inspection, SDK/tracker detection, Clone Watch, Comparison Studio, Privacy Timeline diffing, PDF reports, multi-tenant authentication, or an AI assistant** (scheduled for Phases 4–6).

## Tech Stack

- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, React Router, TanStack Query, Axios, Recharts, Lucide React, React Hook Form, Zod
- **Backend API:** Python 3.11, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, Uvicorn
- **Queue & Broker:** Celery 5.4 + Redis 7 (`redis:7-alpine`, internal-only network, `maxmemory 64mb`)
- **Static Analyzer Worker:** Python 3.11, Androguard 4.1.4, asn1crypto 1.5.1 (non-root container `10001:10001`, read-only filesystem, internal network, subprocess timeout & resource limits)
- **Database:** PostgreSQL 16 (Docker Compose)
- **Infrastructure:** Docker & Docker Compose with health checks

## Quick Start (Docker Compose — Windows PowerShell)

1. Copy the environment template (if `.env` does not already exist):
   ```powershell
   Copy-Item .env.example .env
   ```
   Edit `.env` to choose a local `POSTGRES_PASSWORD`. Never commit `.env`.

2. Build and start all 5 services (`postgres`, `redis`, `backend`, `analyzer-worker`, `frontend`):
   ```powershell
   docker compose up --build
   ```

3. Open the app:
   - **Frontend:** http://localhost:5173
   - **Permission Library:** http://localhost:5173/permissions
   - **Backend API docs (Swagger):** http://localhost:8000/docs
   - **Health check:** http://localhost:8000/api/v1/health

4. Stop services:
   ```powershell
   docker compose down
   ```

## API Endpoints (under `/api/v1`)

- `GET /api/v1/health` — service, DB, and Phase 3 analyzer/intelligence availability
- `POST /api/v1/uploads` — validate, hash, store APK (`0640` group `10001`), and auto-queue analysis via Celery/Redis
- `POST /api/v1/analyses` — enqueue analysis for an existing `apk_file_id` (`202 Accepted`)
- `GET /api/v1/analyses/{id}/status` — poll live status, progress, step, duration, safe error
- `POST /api/v1/analyses/{id}/retry` — re-queue an analysis job (`202 Accepted`)
- `GET /api/v1/analyses/{id}` — full structured report (metadata, permissions, components, certificates, SHA-256, Phase 3 intelligence, limitations)
- `GET /api/v1/analyses/{id}/permissions` — declared permissions (notes declared ≠ runtime use)
- `GET /api/v1/analyses/{id}/metadata` — metadata fields with provenance and extraction status
- `GET /api/v1/analyses/{id}/intelligence` — Phase 3 purpose matching, risk breakdown, confidence, relationships, and dual-mode explanations
- `GET /api/v1/permissions` — neutral Android permission knowledge catalog (filter by `category` and `q`)
- `GET /api/v1/permissions/{permission_name}` — single permission lookup (honestly returns `is_known: false` for uncataloged entries)
- `GET /api/v1/apps`, `POST /api/v1/apps/play-url-inspect`, `GET/PATCH /api/v1/settings` (includes `experience_mode`)

## Running Tests (Windows PowerShell)

Remember to use `npm.cmd` and `python` on Windows PowerShell:

```powershell
# Backend tests (isolated in-memory SQLite + db queue override)
cd backend
if (-not (Test-Path .venv)) {
  python -m venv .venv
  .\.venv\Scripts\python.exe -m pip install -r requirements.txt
}
.\.venv\Scripts\python.exe -m pytest

# Frontend type-check, unit tests, and production build
cd ..\frontend
npm.cmd run typecheck
npm.cmd test
npm.cmd run build
```

## Security & Honesty Notice

- Uploaded APKs are treated as untrusted input and are **never installed, launched, imported, or executed**.
- Parsing runs in the dedicated `analyzer-worker` container (`10001:10001`, `read_only: true`, `no-new-privileges`, `cap_drop: ALL`, `mem_limit: 512m`, `cpus: 1.0`, `pids_limit: 128`, `internal: true` network, `:ro` APK mount) via Celery (`--concurrency=1`) and spawns a short-lived subprocess with **zero database or Redis credentials** and POSIX `setrlimit` caps.
- A Docker container alone does not guarantee complete kernel-level sandbox isolation (see [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)).
- `DEMO` records (`is_demo = true`, including *Simple Calculator*, *Photo Editor*, and *Navigation Application*) remain strictly separated from real static analyses (`is_demo = false`).
- Declared permissions never prove runtime usage or maliciousness, initial risk weights are configurable prioritization heuristics (not scientifically validated predictors), and scores are withheld (`insufficient_evidence`, `score = null`) whenever manifest evidence is missing or analysis fails.
