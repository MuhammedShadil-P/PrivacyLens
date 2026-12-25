# PrivacyLens — Development Status

**Current Phase:** Phase 2 — Real Android APK Static Analyzer (**Completed & Verified**)  
**Last Updated:** 2026-12-26  
**Git Remote:** `https://github.com/MuhammedShadil-P/PrivacyLens.git` (branch `main`; Phase 1 checkpoint `2412057` pushed; **Phase 2 changes NOT pushed yet**)  
**Deployment Status:** Not deployed (Render/Vercel deferred until approved)

---

## Phase 2 Implemented Features
- **Modular Static Analyzer (`backend/app/analyzer/`):**
  - `models.py` — Pure dataclass structures (no SQLAlchemy dependency).
  - `fingerprint.py` — Streaming SHA-256 hash and exact file size calculation.
  - `validator.py` — File bounds, symlink rejection, ZIP header, Zip-Slip, entry count, uncompressed cap, ZIP-bomb ratio, manifest size/presence check.
  - `manifest_parser.py` — Binary Android XML (`AXML`) parsing via **Androguard 4.1.4** + plain XML fallback; extracts package/version/SDKs/compileSdk/platformBuild/application flags/metadata.
  - `metadata_extractor.py` — Field-level provenance (`source`, `status`: `extracted`/`unavailable`, never fabricates missing defaults).
  - `permission_extractor.py` — Exact declared permission strings (`uses-permission`, `uses-permission-sdk-23`), deduplicated with occurrence counts. No Phase 3 purpose/risk classification.
  - `component_extractor.py` — Activities, services, broadcast receivers, content providers, determinable `exported` state (`true`/`false`/`unknown`), required permission, intent filters.
  - `certificate_extractor.py` — Signing schemes (`v1`/`v2`/`v3`/`v3.1`) and X.509 metadata (`subject`, `issuer`, `serial`, validity dates, SHA-256/SHA-1 fingerprints, algorithm) via `asn1crypto 1.5.1`; distinguishes `extracted`/`malformed`/`unavailable`.
  - `orchestrator.py` — Coordinates all modules, computes section extraction statuses, attaches honest limitations.
  - `runner.py` — Subprocess entrypoint with POSIX `resource.setrlimit` caps (memory, CPU, output size).
  - `worker.py` — Isolated PostgreSQL queue worker (`SELECT ... FOR UPDATE SKIP LOCKED`), stripped subprocess env (no `DATABASE_URL`/secrets), hard timeout, atomic DB persistence.
- **Dedicated Isolated Docker Worker (`analyzer-worker`):**
  - `backend/Dockerfile.worker` runs as non-root `10001:10001` (`worker`).
  - `read_only: true`, `tmpfs: /tmp (64m,noexec,nosuid,nodev)`, `cap_drop: [ALL]`, `no-new-privileges:true`, `cpus: 1.0`, `mem_limit: 512m`, `pids_limit: 128`.
  - `/app/uploads` mounted read-only (`:ro`); `privacylens-analysis-net` configured `internal: true` (no internet egress).
- **Non-Destructive Database Migration (`0002_phase2_static_analyzer`):**
  - Extended `analysis_jobs`, `analysis_results`, `declared_permissions` (honest nullable Phase 3 fields).
  - Added `apk_components` and `apk_certificates`.
  - Preserved all 13 Phase 1 tables and all 4 `DEMO` fixtures (`created_demo_apps: 0`).
  - Verified Alembic `compare_metadata` drift check: **`DIFF_COUNT: 0`**.
- **API Endpoints Added (under `/api/v1`):**
  - `POST /api/v1/analyses` (`202 Accepted` — enqueue existing upload)
  - `GET /api/v1/analyses/{id}/status` (live progress & safe errors)
  - `POST /api/v1/analyses/{id}/retry` (`202 Accepted` — re-queue analysis)
  - `GET /api/v1/analyses/{id}/permissions` (declared permissions + declared ≠ runtime note)
  - `GET /api/v1/analyses/{id}/metadata` (metadata with provenance, SHA-256, signing summary)
  - Updated `GET /api/v1/health` (`phase: "phase-2"`, `analysis_engine_available: true`), `POST /api/v1/uploads` (auto-queues to `queued`), and `GET /api/v1/settings` (`active_phase_2`).
- **Frontend Integration:**
  - `UploadPage.tsx` — Live polling status (`queued`/`processing`/`completed`/`partial`/`failed`), progress bar, retry action, direct report link, upload history with real statuses.
  - `SampleReportsPage.tsx` — Clearly separates **Real Static APK Analyses** (`is_demo=false`) from **Sample Demonstration Reports (DEMO)**.
  - `ReportDetailPage.tsx` — Full real static report view: extraction status pills, evidence-backed metadata table, SHA-256 & archive facts, declared permissions, filterable components (All/Activity/Service/Receiver/Provider), signing schemes & certificates, limitations, and re-run button.

## Verification Results (Executed 2026-12-26)
| Check | Status | Result |
|---|---|---|
| Backend `pytest` (`backend\.venv\Scripts\python.exe -m pytest`) | **PASS** | **27/27 passed** (`6.52s`, 1 Starlette/AnyIO deprecation warning) |
| Frontend `npm.cmd run typecheck` | **PASS** | **0 errors** |
| Frontend `npm.cmd test` (Vitest) | **PASS** | **3/3 files, 7/7 passed** |
| Frontend `npm.cmd run build` | **PASS** | Clean code-split build (`index` `46.48 kB` / `15.05 kB` gzip, zero warnings) |
| Alembic migration `0002` & schema drift | **PASS** | `0002_phase2_static_analyzer (head)`, **`DIFF_COUNT: 0`** |
| Worker isolation inspection (`docker inspect`) | **PASS** | `uid=10001`, `ReadonlyRootfs=true`, `CapDrop=[ALL]`, `MemLimit=512m`, `PidsLimit=128`, `no-new-privileges:true`, `/app/uploads:RW=false`, `AnalysisNetInternal=true` |
| Live E2E upload → worker → DB → API | **PASS** | Synthetic APK `3b56127d-ee52-4207-aa9b-ac92c5f0a569` went `queued` → `processing` → `completed` (`8877 ms`), `is_demo=False`, `risk_assessment=None`, all fields extracted accurately |
| Docker services status & RAM | **PASS** | `postgres` (healthy), `backend` (healthy), `frontend` (healthy), `analyzer-worker` (up, `51.25 MiB / 512 MiB`); total `~292 MiB` |

## Defects Caught & Fixed During Phase 2 Build
1. **Windows `os.chown` compatibility** (`backend/app/services/upload_service.py`) — Guarded with `hasattr(os, "chown")` so tests pass on both Windows host and Linux Docker.
2. **PostgreSQL `FOR UPDATE` + `LEFT OUTER JOIN` crash** (`backend/app/analyzer/worker.py`) — Removed `joinedload()` from `_claim_next_job` and loaded `APKFile` separately with `db.get()`.
3. **Vitest duplicate matcher** (`frontend/src/test/ReportDetailPage.test.tsx`) — Updated assertion for self-signed cert Subject + Issuer to `getAllByText(...).toHaveLength(2)`.

## Known Limitations
- **Phase 2 strictly excludes:** Permission purpose intelligence & risk scoring (Phase 3), DEX bytecode inspection & SDK detection & clone detection (Phase 4), version comparison timeline & PDF reports (Phase 5), authentication/authorization expansion (Phase 6), and AI assistant.
- **No multi-tenant auth yet:** Single-user local workspace; ownership checks are deferred to Phase 6.
- **Container sandbox caveat:** Docker shares the host Linux kernel (WSL2 on Windows); for public internet-facing deployments, add microVM sandboxing (e.g., gVisor/Kata/Firecracker) and upload rate limiting.
- **Unsupported binary formats:** Split APKs/App Bundles (`.aab`/`.apks`), full `resources.arsc` localization resolution.
- **Cosmetic warnings:** Starlette/AnyIO deprecation warning in pytest; React Router v7 future flag warnings in Vitest; transitive `npm` audit advisories and `recharts@2.x` deprecation remain from Phase 1.
- **Dev container root user (`backend` & `frontend`):** Retained for Windows bind-mount ergonomics; `analyzer-worker` runs non-root (`10001:10001`).

## Independent Phase 2 Audit Summary (2026-12-26)
| Area | Status | Evidence Summary |
|---|---|---|
| Binary AXML & Androguard 4.1.4 API | **PASS** | All `17/17` APK methods + `AXMLPrinter.get_xml_obj` + `lxml 6.2.1` verified; new `test_binary_axml_manifest_parsing` builds & parses real binary Android XML (`RES_STRING_POOL_TYPE` + namespace/element chunks) end-to-end. |
| Real X.509 certificate extraction | **PASS** | Verified with a generated 2048-bit self-signed X.509 DER cert (`subject`, `issuer`, `serial`, `sha256_rsa`, 64-char SHA-256, 40-char SHA-1) plus malformed/unsigned tests. |
| Independent SHA-256 check | **PASS** | PostgreSQL `sha256_hash` matched `sha256sum /app/uploads/b6ac8aed4ce948b387d2b8430327370c.apk` bit-for-bit (`dc125d64ad3a41b176b7cd71463429702bc55d17849ea3df97ea11007fcc2883`). |
| Live worker isolation probes | **PASS** | Executed inside `privacylens-analyzer-worker`: `UID/GID 10001`, `EROFS` on `/app` & `/app/uploads`, `ENETUNREACH` outbound internet, `backend` unreachable, `/tmp` writable & cleaned up, stripped subprocess env (0 DB/secret keys), `ReadonlyRootfs=true`, `CapDrop=[ALL]`, `MemLimit=512 MiB`, `PidsLimit=128`, `no-new-privileges:true`, `AnalysisNetInternal=true`. |
| Failure, crash, retry & DB integrity | **PASS** | Fixed `worker.py` so failed analyses do **not** create misleading `Report` rows, wrapped `persist_analysis_payload` with rollback + `persistence_failed` fallback so jobs cannot stick in `processing`, and removed unused `joinedload` import. Rebuilt `analyzer-worker`. |
| DEMO vs Real data separation | **PASS** | SQL confirmed `is_demo = f` (`1` job, `1` result, **`0` risk rows**, `sensitive_permissions = NULL`) vs `is_demo = t` (`4` jobs, `4` results, `4` demo risk rows). |
| Regression tests & builds | **PASS** | Backend pytest: **33/33 passed** (`12.91s`); Frontend `tsc -b --noEmit`: `0` errors; Vitest: **7/7 passed**; `vite build`: clean code-split output (`46.48 kB` entry). |
| Docker isolation caveat | **WARNING** | Docker shares the host Linux kernel (WSL2 on Windows) and is not a complete hostile-binary sandbox by itself; add microVM isolation (gVisor/Kata/Firecracker) + upload rate limiting before public internet deployment. |

## Files Modified During Independent Audit Fixes
- `backend/app/analyzer/worker.py` — Suppressed misleading `Report` rows on failed analyses, added DB persistence error rollback/fallback marking job `failed` (`persistence_failed`), removed unused `joinedload` import.
- `backend/tests/test_analyzer_phase2.py` — Added 6 audit tests: real X.509 DER cert, real binary AXML manifest parsing, failed-analysis no-report check, worker subprocess crash handling, retry guards (`400` DEMO / `409` processing / `400` missing APK), and duplicate enqueue isolation.
- `DEVELOPMENT_STATUS.md` — Recorded independent audit matrix & results.

## Next Phase (Awaiting Explicit Approval)
**Phase 3 — Permission Purpose Intelligence & Explainable Risk Scoring** (do not start without approval).
