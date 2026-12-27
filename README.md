# PrivacyLens

[![PrivacyLens CI](https://github.com/MuhammedShadil-P/PrivacyLens/actions/workflows/ci.yml/badge.svg)](https://github.com/MuhammedShadil-P/PrivacyLens/actions/workflows/ci.yml)

**Know what's inside your apps.**

PrivacyLens is an Android privacy intelligence platform built to help everyday Android users, developers, and security researchers understand what Android apps declare they can access, why they might need those permissions, what static code & SDK indicators appear inside them, how their identity compares against reference records, how builds change over time, and how to export branded PDF reports or ask evidence-grounded questions.

## Live Deployment (\$0/mo Free Tier)
- **Web App (Vercel):** https://privacy-lens-pi.vercel.app
- **Backend API (Render):** https://privacylens-backend-8zm0.onrender.com/api/v1/health
- **API Docs (Swagger):** https://privacylens-backend-8zm0.onrender.com/docs

> **Free-tier deployment note:** Real isolated background APK parsing runs locally via Docker Compose (`docker compose up --build`), because Render background workers require a paid instance (\$7/mo) and separate web/worker services need shared S3-compatible storage. On the live free deployment, all `DEMO` reports, 36-permission library, 21-SDK catalog, Identity Watch, Comparison Studio, Privacy Timeline, PDF exports, and grounded Ask PrivacyLens run live against Render PostgreSQL 18.

## Implemented Capabilities (Phases 0–8 Complete)
- **UI & Design System:** Apple-inspired responsive UI (Light/Dark/System themes), global **Simple / Advanced Mode**, 4-card landing page, dashboard, APK upload, app search, Play URL inspector.
- **Real Static APK Analyzer (Local Docker Worker):** Non-root Androguard `4.1.4` worker (`10001:10001`, `read_only`, internal network, stripped subprocess env) extracting binary AXML, metadata, declared permissions, components, X.509 certificates, and SHA-256.
- **Privacy Intelligence:** Celery + Redis queue, 36-permission catalog, contextual purpose matching, deterministic risk & confidence engine (withholds scores when manifest evidence is missing or failed).
- **Advanced Security Intelligence:** Bounded static DEX inspector, 21-SDK signature detector, App Identity & Clone Watch comparisons.
- **Comparisons, Timeline & PDF:** Saved PostgreSQL side-by-side diffs, chronological Privacy Timeline with Recharts, ReportLab PDF export & Print view.
- **Accounts, Watchlists & Assistant:** Hybrid guest + registered accounts (`scrypt` + `HttpOnly` hashed sessions), ownership-enforced watchlists, `/settings`, and grounded local **Ask PrivacyLens** engine.
- **Hardening & CI:** Sliding-window rate limiting, `/api/*` CSP header, ZIP-bomb/Zip-Slip/symlink validation, GitHub Actions CI (`pytest`, `typecheck`, `vitest`, `vite build`, config validation), Render Blueprint + Vercel config.

## Quick Start (Local Docker Compose — Windows PowerShell)

1. Copy `.env.example` to `.env` (if missing) and set a local `POSTGRES_PASSWORD`. Never commit `.env`.
2. Start all 5 services (`postgres`, `redis`, `backend`, `analyzer-worker`, `frontend`):
   ```powershell
   docker compose up --build
   ```
3. Open http://localhost:5173 (Swagger UI: http://localhost:8000/docs).

## Running Tests (Windows PowerShell)

```powershell
# Backend tests (in-memory SQLite + db queue override)
cd backend
.\.venv\Scripts\python.exe -m pytest

# Frontend type-check, unit tests, and production build
cd ..\frontend
npm.cmd run typecheck
npm.cmd test
npm.cmd run build
```

## Security & Documentation
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) · [docs/SECURITY.md](docs/SECURITY.md) · [docs/THREAT_MODEL.md](docs/THREAT_MODEL.md)
- [docs/API.md](docs/API.md) · [docs/TESTING.md](docs/TESTING.md) · [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) · [docs/ROADMAP.md](docs/ROADMAP.md)
- Uploaded APKs are treated as untrusted input and are **never installed, launched, imported, or executed**.
- `DEMO` records (`is_demo = true`) remain strictly separated from real static analyses (`is_demo = false`).
