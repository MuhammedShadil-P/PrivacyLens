# PrivacyLens — Development Status

**Current Phase:** Phase 3 — Privacy Intelligence + Master Spec UI Alignment + Celery/Redis Queue (**Completed, Audited, Live-Verified & Ready for Checkpoint**)  
**Last Updated:** 2026-12-26  
**Git Remote:** `https://github.com/MuhammedShadil-P/PrivacyLens.git` (branch `main`; Phase 1 `2412057`, Phase 2 `4e0db45`, Phase 3 checkpoint pending push below)  
**Deployment Status:** Not deployed (Render/Vercel deferred until approved)

---

## Phase 3 + Scope Alignment Implemented Features
- **Celery + Redis Background Queue (`backend/app/workers/`, `docker-compose.yml`):**
  - Added `redis:7-alpine` (`mem_limit: 96m`, `cpus: 0.25`, `maxmemory 64mb`, `--save ""`, `--appendonly no`, `internal: true` network `privacylens-analysis-net`, no exposed ports).
  - Upgraded `redis==6.4.0` (compatible with `kombu 5.7.0`) and pinned `celery==5.4.0`.
  - `analyzer-worker` runs Celery (`--concurrency=1 --without-gossip --without-mingle --without-heartbeat`) while preserving `user: 10001:10001`, `read_only: true`, `tmpfs /tmp (64m,noexec,nosuid,nodev)`, `cap_drop: [ALL]`, `no-new-privileges:true`, `cpus: 1.0`, `mem_limit: 512m`, `pids_limit: 128`, `/app/uploads:ro`, and `privacylens-analysis-net` only.
  - Added `queue_dispatcher.py` with `QUEUE_BACKEND=celery` (Docker) and `db` fallback (`conftest.py` tests). Added 2s Redis socket timeouts, `max_retries=1`, `retry=False`, and explicit `status_message` updates if broker dispatch fails.
- **Privacy Intelligence Engine (`backend/app/intelligence/`):**
  - `permission_catalog.py` — 36 Android permissions across 13 categories + honest `is_known=False` fallback.
  - `purpose_matcher.py` — Auditable rule engine (`potentially_relevant`, `contextual_review`, `unexpected_for_category`, `insufficient_context`) with reasoning, evidence, confidence, missing information, and limitations.
  - `risk_engine.py` — Deterministic configurable `RiskWeights` (`40/30/15/15`), 6 notable permission combinations, confidence & evidence coverage. Withholds score (`insufficient_evidence`, `score=None`, `confidence_score=0`, `evidence_coverage_pct=0`) whenever `manifest_present is not True` (`False` or `None`).
  - `explanations.py` — Grounded Simple & Advanced Mode summaries derived strictly from computed findings.
- **Database & API (`0003_phase3_privacy_intelligence`):**
  - Extended `user_preferences.experience_mode`, `analysis_results.intelligence_json`, `declared_permissions.{sensitivity_tier,purpose_match_status,purpose_reasoning,purpose_confidence}`, `risk_assessments.{confidence_score,confidence_level,evidence_coverage_pct,breakdown_json,relationships_json,missing_evidence_json}` (nullable `score`, `risk_level` `String(32)`).
  - Seeded 3 Master Spec `DEMO` fixtures (*Simple Calculator (DEMO)*, *Photo Editor (DEMO)*, *Navigation Application (DEMO)*) with computed Phase 3 intelligence (7 `DEMO` apps total).
  - Added `GET /api/v1/permissions`, `GET /api/v1/permissions/{permission_name}`, and `GET /api/v1/analyses/{id}/intelligence`.
  - Updated `GET /api/v1/health` (`phase-3`), `GET/PATCH /api/v1/settings` (`experience_mode`, `queue_backend`, `active_phase_3`), and injected `Settings` cleanly in `analyses.py`.
- **Frontend Master Spec Alignment:**
  - Global **Simple Mode / Advanced Mode** toggle (`ExperienceModeToggle.tsx`, `useExperienceMode.tsx`, persisted in `localStorage` with safe `try/catch` guards + synced to `PATCH /api/v1/settings`).
  - Prominent **4-card Landing page analysis area** (`Upload APK`, `Search by App Name`, `Google Play URL`, `Sample Reports`) + 3 Master Spec demo showcase.
  - `/permissions` Android Permission Library (`PermissionsPage.tsx`) + 5-question `ExpandablePermissionCard.tsx`.
  - `ReportDetailPage.tsx` updated with Phase 3 Risk & Confidence Breakdown, Declared Combinations, Missing Evidence (Advanced Mode), Dual-mode explanations, and `ExpandablePermissionCard`s.

## Phase 3 Completion Check Matrix (Executed 2026-12-26)
| Check | Status | Evidence Summary |
|---|---|---|
| Backend `pytest` (`backend\.venv\Scripts\python.exe -m pytest -q`) | **PASS** | **39/39 passed** (`40.17s`, 1 Starlette/AnyIO deprecation warning). Includes `test_risk_engine_withholds_score_when_manifest_missing_or_unknown` & `test_failed_analysis_persists_no_risk_assessment`. |
| Frontend `npm.cmd run typecheck` | **PASS** | **0 errors** (`tsc -b --noEmit`). |
| Frontend `npm.cmd test` (Vitest) | **PASS** | **3/3 files, 7/7 tests passed** (React Router v7 future flag warnings, Node 26 `localStorage` experimental warning). |
| Frontend `npm.cmd run build` | **PASS** | Clean code-split production build (`index` `50.34 kB` / `15.96 kB` gzip, zero chunk warnings). Re-verified after copy cleanup (`BUILD_EXIT=0`). |
| Live 5-container stack & RAM (`docker compose ps`, `docker stats`) | **PASS** | `postgres` (`44.23 MiB`, healthy), `redis` (`7.59 MiB / 96 MiB`, healthy), `backend` (`154.2 MiB`, healthy), `frontend` (`107.3 MiB`, healthy), `analyzer-worker` (`125.4 MiB / 512 MiB`, running); total **~439 MiB**. |
| Live Phase 3 APIs & Celery/Redis E2E retry | **PASS** | `GET /api/v1/permissions` → **36** perms / **13** categories; `GET /api/v1/apps` → **7** `DEMO` apps; job `523d179d-0731-414c-a7c6-95d0eb7ef111` retried over initial worker (`4,608 ms`) and rebuilt `celery-5dea2d60d980` (**`2,326 ms`**, `completed`, `is_demo: False`, `score: 33.7`, `review_recommended`, `confidence: 48%`, `coverage: 38%`, `contacts_network`). |
| Browser visual verification (`/`, `/permissions`, `/reports`, `/reports/<id>`) | **PASS** | All 4 routes verified visually with **0** console errors and **0** HTTP 4xx/5xx responses. Simple ↔ Advanced Mode switching, 5-question expandable permission card, 4-card landing area, 3 Master Spec demos, and real vs. DEMO separation verified. Simple Mode restored. |
| Code & Security Review (changed files) | **PASS** | Non-root/read-only/internal-network worker preserved; subprocess strips `DATABASE_URL` & `REDIS_URL`; `permissions.py` read-only with bounded query params; no `.env`/`.apk`/secrets staged. |
| Phase 3 Scope Boundary | **PASS** | No DEX inspection, SDK detection, Clone Watch, Comparison Studio, Privacy Timeline diffing, PDF reports, Auth UI, or AI assistant implemented. |

## Defects Caught & Fixed During Phase 3 Verification
1. **Honesty gap on `manifest_present=None` / failed jobs** (`backend/app/intelligence/risk_engine.py`, `backend/app/analyzer/worker.py`) — `manifest_present is not True` returns `insufficient_evidence` (`score=None`, `confidence_score=0`, `evidence_coverage_pct=0`); `worker.py` omits `RiskAssessment`, `intelligence_json`, and `sensitive_permissions` on `failed` jobs.
2. **Test hang / DI bypass against live `.env` Celery setting** (`backend/tests/conftest.py`, `backend/app/api/v1/endpoints/analyses.py`, `backend/app/services/analysis_service.py`) — Injected `Settings` via FastAPI `Depends(get_settings)` and added `queue_backend="db"` in `conftest.py`.
3. **Celery broker outage hang & silent fallback** (`backend/app/workers/celery_app.py`, `backend/app/services/queue_dispatcher.py`, `backend/app/services/upload_service.py`, `backend/app/services/analysis_service.py`) — Added 2s Redis socket timeouts, `max_retries=1`, `retry=False`, and honest `status_message` updates if Redis dispatch fails.
4. **Stale phase copy labels caught in browser check** (`frontend/src/pages/SampleReportsPage.tsx`, `frontend/src/layouts/MarketingLayout.tsx`, `backend/app/analyzer/orchestrator.py`) — Updated Phase 1/2 wording to reflect active Phase 3 capabilities.
5. **Regression tests added** (`backend/tests/test_intelligence_phase3.py`) — Covers `manifest_present=False` and `None`, plus `test_failed_analysis_persists_no_risk_assessment`.

## Remaining Issues & Limitations
- **Minor copy rebuild note:** The 1-line `orchestrator.py` limitation wording update was saved right after the `analyzer-worker` build context snapshot started, so the running container still emits the old *"Phase 2 excludes..."* bullet until the next worker image rebuild (e.g., Phase 4).
- **Score display rounding:** Summary badge shows rounded integer (`34`) while Advanced methodology shows `score=33.7`.
- **Queue caveat:** `analyzer-worker` listens on Redis via Celery rather than polling PostgreSQL; if Redis is unavailable during upload, jobs remain `queued` with a warning until retried.
- **Phase 3 strictly excludes:** DEX inspection, SDK detection, Clone Watch (Phase 4); Comparison Studio, Privacy Timeline diffing, PDF reports (Phase 5); multi-tenant auth & AI assistant (Phase 6).
- **Container sandbox caveat:** Docker shares the host Linux kernel (WSL2 on Windows); pair with microVM isolation (gVisor/Kata/Firecracker) before public internet exposure.
- **Cosmetic warnings:** Starlette/AnyIO deprecation warning in pytest; React Router v7 future flag warnings and Node 26 `localStorage` experimental warning in Vitest; transitive `npm` audit advisories and `recharts@2.x` deprecation remain from Phase 1.

## Next Step (Awaiting Your Approval)
**Phase 4 — Advanced Security Intelligence** (DEX bytecode inspection, SDK/tracker detection, App Identity & Clone Watch, deeper certificate checks). Wait for explicit user approval before starting Phase 4.
