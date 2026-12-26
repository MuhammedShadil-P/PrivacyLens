# PrivacyLens

**Know what's inside your apps.**

PrivacyLens is an Android privacy intelligence platform built to help users understand what Android apps declare they can access, why they might need those permissions, what static code & SDK indicators appear inside them, how their identity compares against reference records, how builds change over time, and how to export clean PDF reports.

> **Phase 5 Status:** PrivacyLens includes the **isolated static APK analyzer** (Androguard 4.1.4), **Celery + Redis background queue**, **Phase 3 Privacy Intelligence** (permission library, purpose matching, deterministic risk & confidence engine, Simple/Advanced Mode), **Phase 4 Advanced Security Intelligence** (bounded static DEX inspection, 21-signature SDK detection, App Identity & Clone Watch), and **Phase 5 Comparison Studio, Privacy Timeline & PDF Reports** (ReportLab).
>
> **Strict Scope Boundary:** Phase 6 features (**multi-tenant authentication/accounts expansion**, **watchlists/notifications**, and **Ask PrivacyLens AI**) are **not** implemented yet.

## Quick Start (Docker Compose — Windows PowerShell)

1. Copy `.env.example` to `.env` (if missing) and set a local `POSTGRES_PASSWORD`. Never commit `.env`.
2. Build and start all 5 services (`postgres`, `redis`, `backend`, `analyzer-worker`, `frontend`):
   ```powershell
   docker compose up --build
   ```
3. Open the app:
   - **Frontend:** http://localhost:5173
   - **Key Routes:** `/dashboard`, `/upload`, `/search`, `/permissions`, `/sdks`, `/identity`, `/compare`, `/timeline`, `/reports`
   - **Backend API docs (Swagger):** http://localhost:8000/docs
   - **Health check:** http://localhost:8000/api/v1/health

## Key API Endpoints (under `/api/v1`)

- `GET /api/v1/health`, `GET/PATCH /api/v1/settings`
- `POST /api/v1/uploads`, `POST /api/v1/analyses`, `GET /api/v1/analyses/{id}/status`, `POST /api/v1/analyses/{id}/retry`
- `GET /api/v1/analyses/{id}`, `/permissions`, `/metadata`, `/intelligence`, `/dex`, `/sdks`, `/identity`
- `GET /api/v1/permissions`, `GET /api/v1/sdks/catalog`, `GET/POST /api/v1/identity/references`, `POST /api/v1/identity/compare`
- `POST/GET /api/v1/comparisons`, `GET/DELETE /api/v1/comparisons/{id}`
- `GET /api/v1/timeline`, `GET /api/v1/timeline/{package_name}`
- `GET /api/v1/reports/{analysis_id}/pdf` — download branded PDF report (`DEMO` or `REAL STATIC ANALYSIS`)

## Running Tests (Windows PowerShell)

```powershell
# Backend tests (47 tests; isolated in-memory SQLite + db queue override)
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
- Parsing runs in the dedicated `analyzer-worker` container (`10001:10001`, `read_only: true`, `no-new-privileges`, `cap_drop: ALL`, `mem_limit: 512m`, `cpus: 1.0`, `pids_limit: 128`, `internal: true` network, `:ro` APK mount) via Celery (`--concurrency=1`) with **zero DB/Redis credentials** in the parser subprocess.
- Static DEX references, SDK matches, and permission diffs never prove runtime execution, data transmission, or malicious behavior.
- Similar names or differing certificates are review indicators, never proof of cloning or malice.
- Docker alone does not guarantee complete kernel-level sandbox isolation (see [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)).
