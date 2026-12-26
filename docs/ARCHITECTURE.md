# PrivacyLens Architecture (Phase 4 — Advanced Security Intelligence)

## Architecture Style: Modular Monolith + Celery/Redis + Dedicated Non-Root Analyzer Worker

PrivacyLens builds on the Phase 1–3 architecture by adding bounded static DEX bytecode inspection (`backend/app/analyzer/dex_inspector.py`), neutral SDK signature detection (`backend/app/intelligence/sdk_detector.py`), and App Identity & Clone Watch comparison (`backend/app/intelligence/identity.py`) — all executed without running or importing untrusted APK/DEX code.

```text
Browser (http://localhost:5173)
  │  Simple / Advanced Mode toggle (localStorage + PATCH /api/v1/settings)
  │  Routes: /, /dashboard, /upload, /search, /permissions, /sdks, /identity, /reports, /reports/:id
  ▼
Frontend (React + TypeScript + Vite + Tailwind CSS)
  ▼
Backend API (FastAPI + Pydantic v2 + SQLAlchemy 2.0 + Alembic 0004)
  ├── PostgreSQL 16 (privacylens-net + privacylens-analysis-net)
  ├── Redis 7 Alpine (privacylens-analysis-net ONLY, maxmemory 64m, no exposed ports)
  └── apk_uploads volume (RW in backend, RO :ro in analyzer-worker)
         ▲
         ▼
analyzer-worker (Celery --concurrency=1, UID/GID 10001, read_only: true, cap_drop: ALL, 512m)
  │  Spawns short-lived subprocess: python -m app.analyzer.runner
  │    • NO DATABASE_URL, REDIS_URL, or secrets in subprocess env
  │    • Manifest, metadata, permissions, components, certificates, SHA-256
  │    • Phase 4 bounded DEX static inspection (≤8 files, ≤16 MiB/file, Androguard DEX + safe string-scan fallback)
  │  If status in (completed, partial): runs Phase 3 intelligence + Phase 4 SDK detector + Identity Watch
  │  Omits RiskAssessment / intelligence_json / sensitive_permissions on failed jobs
  ▼
Persists: AnalysisResult, DeclaredPermission, APKComponent, APKCertificate,
          CodeEvidence, SDKDetection, RiskAssessment, Report
```

## Phase 4 Modules
| Module | Responsibility |
|---|---|
| `backend/app/analyzer/dex_inspector.py` | Bounded static `classes*.dex` inventory, Androguard `DEX` parser + safe raw descriptor/string fallback, 19 static API/pattern rules (preserves up to 5 package segments excluding class name) |
| `backend/app/intelligence/sdk_detector.py` | 21 neutral SDK signatures across 6 categories (Analytics, Advertising, Crash reporting, Attribution, Networking, Social integration); strict prefix matching (`c == p or c.startswith(p + ".")`) prevents sibling namespace false positives |
| `backend/app/intelligence/identity.py` | Deterministic comparison of display name similarity, package ID equality/similarity, and signing cert SHA-256 fingerprint against `IdentityReference` records with explicit uncertainty notes |
| `backend/app/api/v1/endpoints/security_intel.py` | `/sdks/catalog`, `/identity/references` (`GET`/`POST`), `/identity/compare` (`POST`) |
| `backend/alembic/versions/0004_phase4_security_intel.py` | Adds `code_evidence`, `identity_references`, `analysis_results.{dex_summary_json,identity_json}`, `sdk_detections.{matched_evidence,doc_url,source}` |

## Supported Capabilities & Limitations
- **Supported:** Binary AXML + ZIP APKs, v1/v2/v3/v3.1 signing metadata, X.509 DER parsing, Phase 3 permission library & purpose matching & explainable risk/confidence, Phase 4 static DEX API evidence, 21-SDK catalog & detection, App Identity & Clone Watch comparisons.
- **Deferred (Phases 5–6):** Comparison Studio, Privacy Timeline diffing, PDF reports, multi-tenant auth & authorization, Ask PrivacyLens AI.
- **Isolation caveat:** Docker shares the host Linux kernel (WSL2 on Windows); pair with microVM sandboxing (gVisor/Kata/Firecracker) before public internet exposure.
- **Honesty caveats:** Static DEX references never prove runtime invocation or transmission. Similar names or differing certs are review indicators, never proof of cloning or malice.
