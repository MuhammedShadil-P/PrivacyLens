# PrivacyLens Architecture (Phase 3 — Privacy Intelligence + Celery/Redis Queue)

## Architecture Style: Modular Monolith + Celery/Redis + Dedicated Non-Root Analyzer Worker

PrivacyLens extends the Phase 1/2 modular monolith with a lightweight Redis broker + Celery task queue on the internal-only Docker network (`privacylens-analysis-net`) and deterministic Phase 3 Privacy Intelligence modules (`backend/app/intelligence/`). Untrusted APK parsing remains isolated inside the non-root `analyzer-worker` container.

```text
Browser (http://localhost:5173)
  │  Simple Mode / Advanced Mode toggle (localStorage + PATCH /api/v1/settings)
  ▼
Frontend (React + TypeScript + Vite + Tailwind CSS)
  │  Axios + TanStack Query (/api/v1)
  ▼
Backend API (FastAPI + Pydantic v2 + SQLAlchemy 2.0 + Alembic)
  │  Validates uploads, computes SHA-256, stores on apk_uploads (0640, GID 10001)
  │  Creates AnalysisJob (status="queued") — NEVER parses APKs in-process
  │  Dispatches privacylens.analyze_apk_job via Celery (QUEUE_BACKEND=celery)
  ├── PostgreSQL 16 (privacylens-net + privacylens-analysis-net)
  ├── Redis 7 Alpine (privacylens-analysis-net ONLY, maxmemory 64m, no exposed ports)
  └── apk_uploads volume (RW in backend, RO :ro in analyzer-worker)
         ▲
         │ read-only binary mount + internal-only DB/Redis network
         ▼
analyzer-worker (Celery --concurrency=1, UID/GID 10001, read_only: true,
                 cap_drop: ALL, mem: 512m, cpus: 1.0, pids: 128)
  │  Claims queued job (SELECT ... FOR UPDATE SKIP LOCKED)
  │  Spawns short-lived subprocess: python -m app.analyzer.runner
  │    • NO DATABASE_URL, REDIS_URL, or secrets in subprocess env
  │    • POSIX resource.setrlimit (memory, CPU, output size) + hard wall timeout
  │    • Writes structured JSON to /tmp (noexec,nosuid,nodev,64m)
  │    • Never executes, installs, or imports APK code
  │  If status in (completed, partial): runs Phase 3 Privacy Intelligence
  │    (withholds score & RiskAssessment row if failed or manifest missing/unknown)
  ▼
Persists real results (is_demo=false) → AnalysisResult, DeclaredPermission,
APKComponent, APKCertificate, RiskAssessment (if not failed), Report (if not failed)
```

## Static Analyzer Modules (`backend/app/analyzer/`)
| Module | Responsibility |
|---|---|
| `models.py` | Pure dataclass output structures (no SQLAlchemy dependency) |
| `validator.py` | Bounds, ZIP magic header, Zip-Slip, entry count, ZIP-bomb, manifest size/presence check |
| `fingerprint.py` | Streaming SHA-256 digest & exact file size |
| `manifest_parser.py` | Binary AXML (Androguard) + plain XML fallback parsing for `AndroidManifest.xml` |
| `metadata_extractor.py` | Evidence-backed metadata fields (`extracted` vs `unavailable`; no fabricated defaults) |
| `permission_extractor.py` | Exact declared permission strings, deduplication + occurrence count |
| `component_extractor.py` | Activities, services, receivers, providers, determinable `exported` state, permissions, intent-filters |
| `certificate_extractor.py` | Signing schemes (`v1`/`v2`/`v3`/`v3.1`) and X.509 certificate metadata via `asn1crypto` |
| `orchestrator.py` | Coordinates modules, computes section extraction statuses, attaches honest limitations |
| `runner.py` | Subprocess entrypoint with OS `setrlimit` caps |
| `worker.py` | Job claiming (`process_one_job` / `process_specific_job`), stripped-env subprocess timeout, Phase 3 persistence |

## Privacy Intelligence Modules (`backend/app/intelligence/`)
| Module | Responsibility |
|---|---|
| `__init__.py` | `INTELLIGENCE_METHODOLOGY_VERSION = "privacy-intel-v1"` |
| `permission_catalog.py` | Neutral reference catalog (~35 Android permissions across all categories) + honest `is_known=False` fallback |
| `purpose_matcher.py` | Auditable rule engine (`potentially_relevant`, `contextual_review`, `unexpected_for_category`, `insufficient_context`) with reasoning, evidence, confidence, missing info, limitations |
| `risk_engine.py` | Deterministic configurable `RiskWeights` (40/30/15/15), 6 notable permission combinations, confidence & evidence coverage; withholds score (`insufficient_evidence`, `score=None`) whenever `manifest_present is not True` |
| `explanations.py` | Grounded Simple Mode & Advanced Mode summaries generated strictly from computed findings |

## Queue Layer (`backend/app/workers/`, `backend/app/services/queue_dispatcher.py`)
- `celery_app.py` — Configures Celery with `REDIS_URL`, `task_acks_late=True`, `worker_prefetch_multiplier=1`, and 2s Redis socket timeouts so broker outages never hang HTTP requests.
- `tasks.py` — `privacylens.analyze_apk_job` task (`max_retries=0`) calling `process_specific_job()`.
- `queue_dispatcher.py` — Dispatches to Celery when `QUEUE_BACKEND=celery` (`retry=False`) and falls back to `db` mode in tests (`conftest.py`). When broker dispatch fails in Celery mode, the API honestly updates `job.status_message` so users can retry once Redis is reachable.

## Supported Capabilities & Known Limitations
- **Supported:** Binary AXML + ZIP APKs, v1/v2/v3/v3.1 signing metadata presence, X.509 DER parsing, Phase 3 permission knowledge catalog, contextual purpose matching, explainable deterministic risk/confidence assessment, Simple & Advanced Mode UX.
- **Unsupported / Deferred:** Split APKs / App Bundles (`.aab`/`.apks`), `resources.arsc` localization, DEX bytecode inspection (Phase 4), SDK/tracker detection (Phase 4), Clone Watch & identity comparison (Phase 4), Comparison Studio & Privacy Timeline & PDF export (Phase 5), multi-tenant authentication & authorization (Phase 6), AI assistant (Phase 6).
- **Queue fallback caveat:** The Docker `analyzer-worker` runs as a Celery consumer listening to Redis rather than polling PostgreSQL. If Redis restarts or is temporarily unreachable during upload, the job stays `queued` in PostgreSQL with an explicit broker-dispatch warning until retried.
- **Isolation caveat:** Docker containers share the host Linux kernel (WSL2 on Windows). While `analyzer-worker` applies non-root UID, `read_only`, `cap_drop: ALL`, `no-new-privileges`, `internal: true` network, `:ro` upload mount, memory/CPU/PID limits, and stripped-env subprocess timeouts, **Docker alone does not guarantee complete sandbox isolation**. Production internet-facing deployments should pair this design with gVisor/Kata/Firecracker microVMs and upload rate limiting.
