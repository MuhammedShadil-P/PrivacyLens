# PrivacyLens

**Know what's inside your apps.**

PrivacyLens is an Android privacy intelligence platform built to help users understand what Android apps declare they can access, why they might need those permissions, what static code & SDK indicators appear inside them, and how their identity compares against reference records.

> **Phase 4 Status:** PrivacyLens now combines the **isolated static APK analyzer** (Androguard 4.1.4), **Celery + Redis background queue**, **Phase 3 Privacy Intelligence** (permission knowledge catalog, purpose matching, deterministic risk & confidence engine, Simple/Advanced Mode), and **Phase 4 Advanced Security Intelligence** (bounded static DEX inspection, 21-signature SDK/library detection, and App Identity & Clone Watch).
>
> **Strict Scope Boundary:** Phases 5–6 features (**Comparison Studio**, **Privacy Timeline diffing**, **PDF reports**, **multi-tenant authentication**, and **Ask PrivacyLens AI**) are **not** implemented yet.

## Tech Stack

- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, React Router, TanStack Query, Axios, Recharts, Lucide React, React Hook Form, Zod
- **Backend API:** Python 3.11, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, Uvicorn
- **Queue & Broker:** Celery 5.4 + Redis 7 (`redis:7-alpine`, internal-only network, `maxmemory 64mb`)
- **Static Analyzer Worker:** Python 3.11, Androguard 4.1.4, asn1crypto 1.5.1 (non-root container `10001:10001`, read-only filesystem, internal network, subprocess timeout & resource limits)
- **Database:** PostgreSQL 16 (Docker Compose)

## Quick Start (Docker Compose — Windows PowerShell)

1. Copy `.env.example` to `.env` (if missing) and set a local `POSTGRES_PASSWORD`. Never commit `.env`.
2. Build and start all 5 services (`postgres`, `redis`, `backend`, `analyzer-worker`, `frontend`):
   ```powershell
   docker compose up --build
   ```
3. Open the app:
   - **Frontend:** http://localhost:5173
   - **Permission Library:** http://localhost:5173/permissions
   - **SDK Intelligence Catalog:** http://localhost:5173/sdks
   - **App Identity & Clone Watch:** http://localhost:5173/identity
   - **Backend API docs (Swagger):** http://localhost:8000/docs
   - **Health check:** http://localhost:8000/api/v1/health

## Key API Endpoints (under `/api/v1`)

- `GET /api/v1/health` — service, DB, and Phase 4 engine availability
- `POST /api/v1/uploads`, `POST /api/v1/analyses`, `GET /api/v1/analyses/{id}/status`, `POST /api/v1/analyses/{id}/retry`
- `GET /api/v1/analyses/{id}` — full report (metadata, permissions, components, certificates, Phase 3 intelligence, Phase 4 DEX/SDK/identity)
- `GET /api/v1/analyses/{id}/permissions`, `/metadata`, `/intelligence`, `/dex`, `/sdks`, `/identity`
- `GET /api/v1/permissions`, `GET /api/v1/permissions/{permission_name}`
- `GET /api/v1/sdks/catalog` — browse 21 neutral SDK signatures across 6 categories
- `GET /api/v1/identity/references`, `POST /api/v1/identity/references`, `POST /api/v1/identity/compare`
- `GET /api/v1/apps`, `POST /api/v1/apps/play-url-inspect`, `GET/PATCH /api/v1/settings`

## Running Tests (Windows PowerShell)

```powershell
# Backend tests (44 tests; isolated in-memory SQLite + db queue override)
cd backend
.\.venv\Scripts\python.exe -m pytest

# Frontend type-check, unit tests, and production build
cd ..\frontend
npm.cmd run typecheck
npm.cmd test
npm.cmd run build
```

## Security & Honesty Notice

- Uploaded APKs and DEX files are treated as untrusted input and are **never installed, launched, imported, or executed**.
- Parsing runs in the dedicated `analyzer-worker` container (`10001:10001`, `read_only: true`, `no-new-privileges`, `cap_drop: ALL`, `mem_limit: 512m`, `cpus: 1.0`, `pids_limit: 128`, `internal: true` network, `:ro` APK mount) via Celery (`--concurrency=1`) and spawns a short-lived subprocess with **zero database or Redis credentials** and POSIX `setrlimit` caps.
- Static DEX code references and SDK detections **do not prove runtime execution, data transmission, or malicious behavior**.
- Similar app names or differing signing certificates are **review indicators, not proof of cloning or malice**.
- Docker containers alone do not guarantee complete kernel-level sandbox isolation (see [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)).
