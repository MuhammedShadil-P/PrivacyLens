# PrivacyLens — Secure Cloud APK Processing Architecture (Design Blueprint)

> **Status:** Architecture specification only. No paid cloud infrastructure or hosting plan changes have been created. Current free-tier live hosting uses Render Free (`QUEUE_BACKEND=inline`, single-job FIFO subprocess) and Vercel Hobby (`/api` same-origin proxy). Local Docker Compose continues to run the 5-service isolated stack unchanged.

## 1. Current vs. Target Production Architecture

| Layer | Current Free Tier (\$0/mo) | Local Docker Compose | Target Production Cloud |
|---|---|---|---|
| Frontend | Vercel Hobby (`/api` rewrite → Render) | Vite dev server + proxy | Vercel / CDN with same-origin `/api` proxy |
| API Server | Render Free (non-root Docker, `USER 10001`) | `backend` container (`no-new-privileges`, `cap_drop: ALL`) | Stateless autoscaled FastAPI replicas behind WAF/TLS |
| APK Storage | Local ephemeral disk + auto-delete after analysis | Shared named Docker volume (`:ro` to worker) | Private S3 / Cloudflare R2 bucket (SSE-KMS, 24h lifecycle rule) |
| Queue | In-memory FIFO thread (`QUEUE_BACKEND=inline`) | Redis 7 (`internal: true` network) + Celery | Managed Redis / SQS with DLQ + visibility timeout |
| Analyzer Worker | Stripped-env subprocess (`setrlimit`, 380 MB, 60s) | Dedicated `analyzer-worker` (`read_only`, `no-new-privileges`, `cap_drop: ALL`, `internal: true` network) | Dedicated worker pool inside microVM sandbox (**gVisor / Kata / Firecracker**) |
| Database | Render Postgres Free (**expires Jan 25, 2027**) | PostgreSQL 16 persistent volume | Managed HA PostgreSQL (automated daily backups + PITR) |
| Rate Limiting | In-memory per instance (real proxy IP) | In-memory per instance | Shared Redis sliding-window limiter |

## 2. Target Data Flow (Zero Shared Local Disk Required)

```mermaid
flowchart LR
    U["Browser (Same-Origin /api)"] -->|HTTPS + HttpOnly Cookie| API["FastAPI API"]
    API -->|Validate magic bytes + ZIP limits + SHA-256| S3["Private Object Storage (S3 / R2, SSE, 24h TTL)"]
    API -->|Create AnalysisJob (queued)| DB["PostgreSQL"]
    API -->|Enqueue job_id + object_key| Q["Durable Queue (SQS / Managed Redis)"]
    Q --> W["MicroVM Analyzer Worker (No Egress, Non-Root, RO RootFS)"]
    W -->|Fetch object via short-lived scoped GET| S3
    W -->|Parse statically inside stripped-env subprocess| TMP["Ephemeral tmpfs (noexec,nosuid,nodev)"]
    W -->|Write signed result JSON + status| DB
    W -->|Delete raw APK object on completion| S3
```

## 3. Security Controls Required Before Scaling to Public Untrusted APKs
1. **True sandbox isolation (microVM):** Docker shares the host Linux kernel; a kernel or parser exploit inside a container is higher risk. Run each untrusted APK job inside an ephemeral **Firecracker / Kata / gVisor** sandbox with zero network egress, read-only rootfs, `noexec,nosuid,nodev` tmpfs, strict CPU/memory/FD/PID/wall-clock limits, and immediate sandbox teardown after one job.
2. **Short-lived object storage credentials:** The API receives uploads and stores them privately under opaque UUID keys (`apks/<uuid>.apk`) with server-side encryption, blocked public access, and a 24-hour bucket lifecycle expiration backstop in addition to immediate post-analysis deletion.
3. **No DB credentials inside the parser:** The worker orchestrator retrieves the APK and persists results; the actual parser subprocess (`app.analyzer.runner`) runs with a stripped environment (`PATH`, `PYTHONPATH`, `TMPDIR`, limits only) and never sees `DATABASE_URL`, Redis URLs, or API keys.
4. **Queue hardening & idempotency:** Deduplicate retries safely, cap max retry attempts (`3`), route repeated crashes/timeouts to a dead-letter queue (`dlq`), and never expose stack traces, object keys, or internal filesystem paths in client responses.
5. **Dual-layer multi-tenant isolation:** Keep `owner_key` checks at the API/service layer AND evaluate PostgreSQL Row-Level Security (RLS) policies on tenant-owned tables (`apk_files`, `analysis_jobs`, `comparisons`, `identity_references`, `user_preferences`, `watchlists`).
6. **Observability & disaster recovery:** Centralize structured JSON logs (`request_id`, `job_id`, `error_code`, never tokens or emails), attach Sentry/OTel or `ERROR_WEBHOOK_URL`, and run automated daily `pg_dump` backups with periodic restore drills.
