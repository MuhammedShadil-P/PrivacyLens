# PrivacyLens

**Know what's inside your apps.**

PrivacyLens is an Android privacy intelligence platform built to help users understand what Android apps declare they can access, which SDKs they include, and what privacy risks may be associated with them.

> **Phase 1 Status:** This repository currently contains the **Phase 1 foundation** — modular monolith architecture, Apple-inspired UI with Light/Dark/System themes, FastAPI REST API, PostgreSQL schema & Alembic migrations, strict APK upload intake validation, and clearly labeled **DEMO** sample reports. The real static APK analysis engine (manifest/DEX parsing, SDK detection, risk scoring, clone indicators, AI explanations, and PDF reports) is scheduled for **Phase 2+**.

## Tech Stack

- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, React Router, TanStack Query, Axios, Recharts, Lucide React, React Hook Form, Zod
- **Backend:** Python 3.11, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, Uvicorn
- **Database:** PostgreSQL 16 (Docker Compose)
- **Infrastructure:** Docker & Docker Compose with health checks

## Quick Start (Docker Compose — Windows PowerShell)

1. Copy the environment template (if `.env` does not already exist):
   ```powershell
   Copy-Item .env.example .env
   ```
   Edit `.env` to choose a local `POSTGRES_PASSWORD`. Never commit `.env`.

2. Build and start all services (`postgres`, `backend`, `frontend`):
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
   (Add `-v` only if you want to wipe the local PostgreSQL and upload volumes.)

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

## Security Notice

- Uploaded APKs are validated (extension, size, magic bytes, sanitized filename, path traversal guard, SHA-256) and stored under generated UUID filenames outside any static web root.
- Uploaded APKs are **never executed**.
- Sample/seed data is strictly marked `DEMO` (`is_demo = true`) and is **not** real APK analysis.
- A permissions list alone never proves an application is malicious.

## Project Structure

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for architecture details and [DEVELOPMENT_STATUS.md](DEVELOPMENT_STATUS.md) for the live phase status log.
