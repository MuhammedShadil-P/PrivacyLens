# PrivacyLens

[![PrivacyLens CI](https://github.com/MuhammedShadil-P/PrivacyLens/actions/workflows/ci.yml/badge.svg)](https://github.com/MuhammedShadil-P/PrivacyLens/actions/workflows/ci.yml)

**Know what's inside your apps.**

PrivacyLens is an Android privacy intelligence platform built to help everyday Android users, developers, and security researchers understand what Android apps declare they can access, why they might need those permissions, what static code & SDK indicators appear inside them, how their identity compares against reference records, how builds change over time, and how to export branded PDF reports or ask evidence-grounded questions.

> **Current Status — Phase 6 Complete:** PrivacyLens now implements the full modular-monolith platform across **Phases 0–6**:
> - **Phase 1:** Apple-inspired responsive UI (Light/Dark/System themes), landing 4-card analysis area, dashboard, APK upload intake, app search, Play URL inspector, PostgreSQL + Docker Compose.
> - **Phase 2:** Real isolated non-root Android APK static analyzer (Androguard `4.1.4`, binary AXML, permissions, components, X.509 certificates, SHA-256).
> - **Phase 3:** Celery + Redis background queue, 36-permission neutral knowledge catalog, contextual purpose matching, explainable deterministic risk & confidence engine, global **Simple / Advanced Mode**.
> - **Phase 4:** Bounded static DEX inspection, 21-signature SDK/library detection, App Identity & Clone Watch comparisons.
> - **Phase 5:** Comparison Studio (saved PostgreSQL diffs), Privacy Timeline (sequential diffs + Recharts), ReportLab PDF report export & Print view.
> - **Phase 6:** Hybrid guest + registered accounts (`scrypt` + HttpOnly hashed sessions), ownership-enforced watchlists, `/settings`, and **Ask PrivacyLens** grounded fallback assistant.

## Quick Start (Docker Compose — Windows PowerShell)

1. Copy `.env.example` to `.env` (if missing) and set a local `POSTGRES_PASSWORD`. Never commit `.env`.
2. Build and start all 5 services (`postgres`, `redis`, `backend`, `analyzer-worker`, `frontend`):
   ```powershell
   docker compose up --build
   ```
3. Open the app:
   - **Frontend:** http://localhost:5173
   - **Routes:** `/dashboard`, `/upload`, `/search`, `/permissions`, `/sdks`, `/identity`, `/compare`, `/timeline`, `/assistant`, `/reports`, `/settings`, `/login`
   - **Backend API docs (Swagger):** http://localhost:8000/docs
   - **Health check:** http://localhost:8000/api/v1/health

## Running Tests (Windows PowerShell)

```powershell
# Backend tests (50 tests; isolated in-memory SQLite + db queue override)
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
- Passwords use salted stdlib `scrypt`; session tokens are stored SHA-256 hashed in PostgreSQL and delivered via HttpOnly `SameSite=Lax` cookies (`COOKIE_SECURE=true` recommended in HTTPS production).
- Static DEX references, SDK matches, and permission diffs never prove runtime execution, data transmission, or malicious behavior.
- Similar names or differing certificates are review indicators, never proof of cloning or malice.
- `DEMO` records (`is_demo = true`) remain strictly separated from real static analyses (`is_demo = false`).
- Docker alone does not guarantee complete kernel-level sandbox isolation (see [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)).
