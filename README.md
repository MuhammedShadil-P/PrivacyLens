# PrivacyLens

[![PrivacyLens CI](https://github.com/MuhammedShadil-P/PrivacyLens/actions/workflows/ci.yml/badge.svg)](https://github.com/MuhammedShadil-P/PrivacyLens/actions/workflows/ci.yml)

**Know what's inside your apps.**

PrivacyLens is an Android privacy intelligence platform built to help everyday Android users, developers, and security researchers understand what Android apps declare they can access, why they might need those permissions, what static code & SDK indicators appear inside them, how their identity compares against reference records, how builds change over time, and how to export branded PDF reports or ask evidence-grounded questions.

## Live Deployment (\$0/mo Free Tier)
- **Web App (Vercel):** https://privacy-lens-pi.vercel.app
- **Backend API (Vercel same-origin proxy → Render):** `https://privacy-lens-pi.vercel.app/api/v1/health`
- **Direct Backend API (Render):** https://privacylens-backend-8zm0.onrender.com/api/v1/health
- **API Docs (Swagger):** https://privacylens-backend-8zm0.onrender.com/docs

> **Free-tier deployment notes:**
> - On Render Free (`render.yaml`), `QUEUE_BACKEND=inline` runs a single-job-at-a-time FIFO worker thread inside the web container that spawns the existing stripped-environment isolated subprocess (`python -m app.analyzer.runner`, capped to 380 MB RAM / 60 s timeout). APKs are **never executed, installed, or imported**.
> - Render Free web services sleep after ~15 minutes idle (up to ~55 s cold start); the frontend uses a 65 s request timeout and displays a *"Waking the server…"* banner.
> - **Important:** Free Render PostgreSQL expires **30 days after creation**. Back up and migrate to a persistent free Postgres provider (e.g., Neon / Supabase) or upgrade before expiry. See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

## Key Capabilities
- **UI & Design System:** Apple-inspired responsive UI (Light/Dark/System themes), global **Simple / Advanced Mode**, 4-card landing page, dashboard, APK upload (with **Start analysis** for `awaiting_start` jobs), app search, and Play URL inspector.
- **Static APK Analyzer:** Non-root container (`USER 10001:10001`) running Androguard `4.1.4` inside a stripped-environment subprocess (single-job `inline` mode on Render Free, dedicated `celery` + Redis worker locally via Docker Compose) extracting binary AXML, metadata, declared permissions, components, X.509 certificates, and SHA-256.
- **Privacy Intelligence:** 36-permission catalog, contextual purpose matching, deterministic risk & confidence engine (withholds scores when manifest evidence is missing or failed).
- **Security Intelligence:** Bounded static DEX inspector, 21-SDK signature detector, App Identity & Clone Watch (private per-user/guest custom references).
- **Comparisons, Timeline & PDF:** Saved PostgreSQL side-by-side diffs, chronological Privacy Timeline with Recharts, ReportLab PDF export & Print view.
- **Accounts, Isolation & Assistant:** Hybrid guest (`HttpOnly` `plens_guest` cookie) + registered accounts (`scrypt` + `HttpOnly` hashed sessions), per-user/guest isolation across uploads, analyses, comparisons, identity references, and settings; ownership-checked start/retry/delete; grounded **Ask PrivacyLens** fallback engine.
- **Hardening & CI:** Real client IP extraction (`CF-Connecting-IP` / `X-Real-IP` / `X-Forwarded-For`), sliding-window rate limiting on uploads, auth, assistant, analyses, comparisons, PDF export, and identity checks; `/api/*` CSP header; ZIP-bomb/Zip-Slip/symlink validation; GitHub Actions CI.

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
