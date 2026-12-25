# PrivacyLens

**Know what's inside your apps.**

PrivacyLens is an Android privacy intelligence platform built to help users understand what Android apps declare they can access, which SDKs they include, and what privacy risks may be associated with them.

> **Phase 2 Status:** PrivacyLens now includes a **real, evidence-based Android APK Static Analyzer** powered by **Androguard 4.1.4**, running inside a dedicated, isolated, non-root Docker worker (`analyzer-worker`).
>
> **Strict Scope Boundary:** Phase 2 extracts APK structure/integrity, metadata (with source provenance), `AndroidManifest.xml`, declared permissions, components (activities/services/receivers/providers), certificate/signing metadata, and SHA-256 digests. **Phase 2 does NOT implement permission purpose intelligence, risk scoring, DEX inspection, SDK detection, clone indicators, AI explanations, version timelines, or PDF export** (scheduled for Phases 3–5).

## Tech Stack

- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, React Router, TanStack Query, Axios, Recharts, Lucide React, React Hook Form, Zod
- **Backend API:** Python 3.11, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, Uvicorn
- **Static Analyzer Worker:** Python 3.11, Androguard 4.1.4, asn1crypto 1.5.1 (non-root container `10001:10001`, read-only filesystem, internal network, subprocess timeout & resource limits)
- **Database:** PostgreSQL 16 (Docker Compose)
- **Infrastructure:** Docker & Docker Compose with health checks

## Quick Start (Docker Compose — Windows PowerShell)

1. Copy the environment template (if `.env` does not already exist):
   ```powershell
   Copy-Item .env.example .env
   ```
   Edit `.env` to choose a local `POSTGRES_PASSWORD`. Never commit `.env`.

2. Build and start all services (`postgres`, `backend`, `analyzer-worker`, `frontend`):
   ```powershell
   docker compose up --build
   ```

3. Open the app:
   - **Frontend:** http://localhost:5173
   - **Backend API docs (Swagger):** http://localhost:8000/docs
   - **Health check:** http://localhost:8000/api/v1/health

4. Stop services:
   ```powershell
   docker compose down
   ```

## Phase 2 API Endpoints

- `GET /api/v1/health` — service, DB, and analyzer availability
- `POST /api/v1/uploads` — validate, hash, store APK (`0640` group `10001`), and auto-queue analysis
- `POST /api/v1/analyses` — enqueue analysis for an existing `apk_file_id` (`202 Accepted`)
- `GET /api/v1/analyses/{id}/status` — poll live status, progress, step, duration, safe error
- `POST /api/v1/analyses/{id}/retry` — re-queue an analysis job (`202 Accepted`)
- `GET /api/v1/analyses/{id}` — full structured report (metadata, permissions, components, certificates, SHA-256, limitations)
- `GET /api/v1/analyses/{id}/permissions` — declared permissions (notes declared ≠ runtime use)
- `GET /api/v1/analyses/{id}/metadata` — metadata fields with provenance and extraction status
- `GET /api/v1/apps`, `POST /api/v1/apps/play-url-inspect`, `GET/PATCH /api/v1/settings`

## Running Tests (Windows PowerShell)

Remember to use `npm.cmd` and `python` on Windows PowerShell:

```powershell
# Backend tests (uses isolated in-memory SQLite fixture)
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
- Parsing runs in the dedicated `analyzer-worker` container (`10001:10001`, `read_only: true`, `no-new-privileges`, `cap_drop: ALL`, `mem_limit: 512m`, `cpus: 1.0`, `pids_limit: 128`, `internal: true` network, `:ro` APK mount) and spawns a short-lived subprocess with **zero database credentials** and POSIX `setrlimit` caps.
- A Docker container alone does not guarantee complete kernel-level sandbox isolation (see [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)).
- `DEMO` records (`is_demo = true`) remain strictly separated from real static analyses (`is_demo = false`).
- Declared permissions never prove runtime usage or maliciousness, and certificate presence does not prove trustworthiness.
