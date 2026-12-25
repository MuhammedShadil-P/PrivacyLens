# PrivacyLens Architecture (Phase 1 Foundation)

## Architecture Style: Modular Monolith

PrivacyLens uses a single deployable backend modular monolith alongside a React SPA frontend and PostgreSQL database. Unnecessary microservices are intentionally avoided in Phase 1 to keep local development, debugging, and future Render/Vercel deployment straightforward.

```text
Browser (http://localhost:5173)
  │
  ▼
Frontend (React + TypeScript + Vite + Tailwind CSS)
  │  Axios + TanStack Query (/api/v1 via Vite proxy in dev, or VITE_API_BASE_URL in prod)
  ▼
Backend (FastAPI + Pydantic v2 + SQLAlchemy 2.0 + Alembic)
  │  Structured logging, safe error handling, APK upload validation
  ├── PostgreSQL 16 (13 foundation tables, DEMO seed records marked is_demo=true)
  └── Isolated Upload Volume (/app/uploads — non-executable, UUID filenames, SHA-256)
```

## Module Boundaries

### Frontend (`frontend/src/`)
- `components/ui/` — Reusable primitive components (buttons, cards, badges, inputs, skeletons).
- `components/navigation/` — Responsive navbar, app shell sidebar, mobile drawer, theme toggle (`light` / `dark` / `system`).
- `components/upload/` — APK drag-and-drop uploader, client-side Zod/extension/size checks, upload history.
- `components/shared/` — `BrandLogo`, `DemoBadge`, `ApiStatusPill`, `PageHeader`, `ErrorBanner`.
- `layouts/` — `MarketingLayout` (landing) and `AppLayout` (dashboard/tools).
- `pages/` — Landing, Dashboard, Upload, Search, Sample Reports, Report Detail, Not Found.
- `services/` — Axios instance and typed PrivacyLens API functions.
- `schemas/` & `types/` — Zod validation schemas and TypeScript API contracts.

### Backend (`backend/app/`)
- `core/` — Environment config, structured logging, security helpers (filename sanitization, path traversal protection, ZIP/APK magic bytes, streaming SHA-256), safe exception handlers.
- `database/` — SQLAlchemy declarative base, session management, DB health ping, idempotent DEMO seed script.
- `models/` — All 13 foundation tables (`users`, `sessions`, `user_preferences`, `applications`, `apk_files`, `watchlists`, `analysis_jobs`, `analysis_results`, `declared_permissions`, `risk_assessments`, `sdk_detections`, `version_history`, `reports`).
- `schemas/` — Pydantic v2 request/response DTOs.
- `services/` — Business logic separated from FastAPI route handlers.
- `api/v1/` — Versioned REST endpoints (`/health`, `/apps`, `/analyses`, `/uploads`, `/settings`).

## Security Design for Untrusted APKs
1. **No execution** — Uploaded APKs are never executed, installed, or unpacked into a web-served directory.
2. **Defense-in-depth upload validation** — Extension check (`.apk`), non-empty check, configurable max size (`MAX_UPLOAD_SIZE_MB`), ZIP/APK magic-bytes check (`PK\x03\x04` / `PK\x05\x06` / `PK\x07\x08`), filename sanitization, path traversal rejection, and UUID storage filename.
3. **Future Phase 2+ requirement** — Real static analysis (manifest/DEX/SDK parsing) must run inside isolated, non-root, memory/CPU-limited worker containers with no outbound network access and read-only binary mounts.

## Honest Data Separation
- Every demonstration record in PostgreSQL carries `is_demo = true` and `data_origin = "DEMO"`.
- Uploaded APKs in Phase 1 create `analysis_jobs` with `status = "queued_phase1"` and explicitly report that the real static analysis engine is planned for Phase 2.
- Google Play URL inspection extracts the package ID client/server-side and clearly explains that a Play Store URL does not provide the APK binary for analysis.
