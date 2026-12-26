# PrivacyLens Architecture (Phase 6 — Complete Platform Foundation)

## Modular Monolith + Celery/Redis + Dedicated Non-Root Analyzer Worker

```text
Browser (http://localhost:5173)
  │  Simple / Advanced Mode + Light / Dark / System Theme + HttpOnly session cookie
  │  Routes: /, /dashboard, /upload, /search, /permissions, /sdks, /identity,
  │          /compare, /timeline, /assistant, /reports, /reports/:id, /settings, /login
  ▼
Frontend (React 18 + TypeScript + Vite + Tailwind CSS + Recharts + TanStack Query)
  ▼
Backend API (FastAPI + Pydantic v2 + SQLAlchemy 2.0 + Alembic 0005 + ReportLab 4.2.5)
  ├── Core Auth: stdlib scrypt + SHA-256 hashed DB sessions (HttpOnly, SameSite=Lax)
  ├── Grounded Assistant: Ask PrivacyLens deterministic citation engine (no external AI key required)
  ├── PostgreSQL 16 (privacylens-net + privacylens-analysis-net)
  ├── Redis 7 Alpine (privacylens-analysis-net ONLY, maxmemory 64m, no exposed ports)
  └── apk_uploads volume (RW in backend, RO :ro in analyzer-worker)
         ▲
         ▼
analyzer-worker (Celery --concurrency=1, UID/GID 10001, read_only: true, cap_drop: ALL, 512m)
  └─ Isolated subprocess: manifest, metadata, permissions, components, certs, DEX, SDKs, identity
```

## Phase 6 Modules
| Module | Responsibility |
|---|---|
| `backend/app/core/auth.py` | Salted `scrypt` hashing, constant-time compare, SHA-256 hashed session tokens, `get_optional_user` / `require_user` |
| `backend/app/api/v1/endpoints/auth.py` | `/auth/register`, `/auth/login`, `/auth/logout`, `/auth/me` (guest-friendly) |
| `backend/app/api/v1/endpoints/phase6.py` | Auth-protected owner-scoped `/watchlists` CRUD + `/assistant/suggestions` + `/assistant/ask` |
| `backend/app/intelligence/assistant.py` | Grounded local Q&A engine citing stored analysis evidence, separating facts from interpretations |
| `frontend/src/pages/{AuthPage,AssistantPage,SettingsPage}.tsx` | Login/Register, Ask PrivacyLens Q&A, Settings & Watchlists UI |

## Security Caveats for Public Production (Phase 7/8 Hardening)
- Docker containers share the host Linux kernel (WSL2 on Windows); pair with microVM isolation (gVisor/Kata/Firecracker) and upload rate limiting before internet exposure.
- Set `COOKIE_SECURE=true` behind HTTPS reverse proxies and configure CSRF tokens if deploying cross-origin.
- Keep `AI_API_KEY` strictly server-side if enabling an optional external LLM provider in the future.
