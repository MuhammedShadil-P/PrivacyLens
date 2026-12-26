# PrivacyLens Architecture (Phase 5 — Comparison Studio, Privacy Timeline & PDF Reports)

## Modular Monolith + Celery/Redis + Dedicated Non-Root Analyzer Worker

PrivacyLens extends the Phase 1–4 architecture with persisted side-by-side comparisons (`comparisons` table), chronological build timelines (`timeline_service.py`), and pure-Python ReportLab PDF generation (`backend/app/reports/pdf_generator.py`).

```text
Browser (http://localhost:5173)
  │  Routes: /, /dashboard, /upload, /search, /permissions, /sdks, /identity,
  │          /compare, /timeline, /reports, /reports/:id
  ▼
Frontend (React + TypeScript + Vite + Tailwind CSS + Recharts)
  ▼
Backend API (FastAPI + Pydantic v2 + SQLAlchemy 2.0 + Alembic 0005 + ReportLab 4.2.5)
  ├── PostgreSQL 16 (privacylens-net + privacylens-analysis-net)
  ├── Redis 7 Alpine (privacylens-analysis-net ONLY, maxmemory 64m, no exposed ports)
  └── apk_uploads volume (RW in backend, RO :ro in analyzer-worker)
         ▲
         ▼
analyzer-worker (Celery --concurrency=1, UID/GID 10001, read_only: true, cap_drop: ALL, 512m)
  └─ Isolated subprocess: manifest, metadata, permissions, components, certs, DEX, SDKs, identity
```

## Phase 5 Modules
| Module | Responsibility |
|---|---|
| `backend/app/intelligence/comparison.py` | Deterministic side-by-side diffing (metadata, permissions, SDKs, DEX static evidence, certificates, score/confidence deltas) |
| `backend/app/services/timeline_service.py` | Chronological build grouping by `package_name` with sequential permission/hash/cert diffs + clearly labeled `DEMO` history |
| `backend/app/reports/pdf_generator.py` | ReportLab 4.2.5 branded PDF export with XML text escaping, safe attachment filenames, and `DEMO` vs `REAL STATIC ANALYSIS` banners |
| `backend/app/api/v1/endpoints/phase5.py` | `/comparisons` CRUD, `/timeline` index & package detail, `/reports/{id}/pdf` |
| `backend/alembic/versions/0005_phase5_comparisons.py` | Non-destructive migration adding `comparisons` table |

## Deferred (Phase 6)
- Multi-tenant user registration/login/session authorization, watchlists/notifications, Ask PrivacyLens AI assistant, multilingual explanations.
- **Isolation caveat:** Docker shares the host Linux kernel (WSL2 on Windows); pair with microVM sandboxing before public internet exposure.
