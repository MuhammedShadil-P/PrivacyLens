# PrivacyLens Architecture (Phase 2 — Isolated Static APK Analyzer)

## Architecture Style: Modular Monolith + Dedicated Non-Root Analyzer Worker

PrivacyLens preserves the Phase 1 modular monolith architecture while separating untrusted APK parsing out of the FastAPI API process into a dedicated, resource-limited, non-root worker container (`analyzer-worker`).

```text
Browser (http://localhost:5173)
  │
  ▼
Frontend (React + TypeScript + Vite + Tailwind CSS)
  │  Axios + TanStack Query (/api/v1)
  ▼
Backend API (FastAPI + Pydantic v2 + SQLAlchemy 2.0 + Alembic)
  │  Validates uploads, computes SHA-256, stores on apk_uploads (0640, GID 10001)
  │  Enqueues AnalysisJob (status="queued") — NEVER parses APKs in-process
  ├── PostgreSQL 16 (privacylens-net + privacylens-analysis-net)
  └── apk_uploads volume (RW in backend, RO :ro in analyzer-worker)
         ▲
         │ read-only binary mount + internal-only DB network
         ▼
analyzer-worker (UID/GID 10001, read_only: true, cap_drop: ALL, mem: 512m, cpus: 1.0)
  │  Polls queued jobs (SELECT ... FOR UPDATE SKIP LOCKED)
  │  Spawns short-lived subprocess: python -m app.analyzer.runner
  │    • NO DATABASE_URL or secrets in subprocess env
  │    • POSIX resource.setrlimit (memory, CPU, output size) + hard wall timeout
  │    • Writes structured JSON to /tmp (noexec,nosuid,nodev,64m)
  │    • Never executes, installs, or imports APK code
  ▼
Persists real results (is_demo=false) → AnalysisResult, DeclaredPermission,
APKComponent, APKCertificate, Report
```

## Analyzer Modules (`backend/app/analyzer/`)
| Module | Responsibility |
|---|---|
| `models.py` | Pure dataclass output structures (no SQLAlchemy dependency) |
| `validator.py` | Bounds, ZIP magic header, Zip-Slip, entry count, ZIP-bomb, manifest size/presence check |
| `fingerprint.py` | Streaming SHA-256 digest & exact file size |
| `manifest_parser.py` | Binary AXML (Androguard) + plain XML fallback parsing for `AndroidManifest.xml` |
| `metadata_extractor.py` | Evidence-backed metadata fields (`extracted` vs `unavailable`; no fabricated defaults) |
| `permission_extractor.py` | Exact declared permission strings, deduplication + occurrence count (`uses-permission`, `uses-permission-sdk-23`) |
| `component_extractor.py` | Activities, services, receivers, providers, determinable `exported` state (`true`/`false`/`unknown`), permissions, intent-filters |
| `certificate_extractor.py` | Signing schemes (`v1`/`v2`/`v3`/`v3.1`) and X.509 certificate metadata via `asn1crypto` |
| `orchestrator.py` | Coordinates modules, computes section extraction statuses, attaches honest limitations |
| `runner.py` | Subprocess entrypoint with OS `setrlimit` caps |
| `worker.py` | Long-running PostgreSQL queue worker, subprocess timeout manager, atomic DB persistence |

## Supported Capabilities & Known Limitations
- **Supported:** Binary Android XML (`AXML`), standard ZIP-packaged APKs, v1/v2/v3/v3.1 signing metadata presence, X.509 DER parsing, missing/malformed manifest & cert reporting without crashing.
- **Unsupported / Deferred:** Split APKs / App Bundles (`.aab`/`.apks`), `resources.arsc` full localization lookup, DEX bytecode inspection (Phase 4), SDK detection (Phase 4), permission purpose/risk scoring (Phase 3), clone indicators (Phase 4), AI explanations, PDF reports (Phase 5), multi-tenant authentication & authorization (Phase 6).
- **Isolation caveat:** Docker containers share the host Linux kernel (WSL2 on Windows). While `analyzer-worker` applies non-root UID, `read_only`, `cap_drop: ALL`, `no-new-privileges`, `internal: true` network, `:ro` upload mount, memory/CPU/PID limits, and stripped-env subprocess timeouts, **Docker alone does not guarantee complete sandbox isolation**. Production internet-facing deployments should pair this design with gVisor/Kata/Firecracker microVMs and upload rate limiting.
