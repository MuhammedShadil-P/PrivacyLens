# PrivacyLens — Security Architecture

PrivacyLens handles untrusted Android APK binaries, archive metadata, user accounts, and PDF exports. Security controls are enforced in depth across intake, parsing, API, storage, and authentication layers.

## 1. Untrusted APK & DEX Processing
- **Never executed:** Uploaded APKs and DEX files are never installed, launched, imported, or executed.
- **Intake validation (`backend/app/core/security.py`, `upload_service.py`):**
  - `.apk` extension check and ZIP magic-byte header validation.
  - Streaming size cap (`MAX_UPLOAD_SIZE_MB`, default `100 MB`) plus early `Content-Length` `413` rejection.
  - Empty file rejection and safe filename sanitization (path traversal blocked).
  - Metadata-only ZIP central directory safety inspection (Zip-Slip, entry count, uncompressed cap, ZIP-bomb ratio).
  - Atomic `mkstemp()` + `os.replace()` into UUID-named files outside public web roots (`0640`, group `10001`).
  - SHA-256 computed from raw binary bytes during streaming upload.
- **Isolated worker (`analyzer-worker`, `docker-compose.yml`):**
  - Non-root UID/GID `10001:10001`, `read_only: true` root filesystem.
  - `tmpfs: /tmp (64m,noexec,nosuid,nodev)`, `cap_drop: [ALL]`, `no-new-privileges:true`.
  - `cpus: 1.0`, `mem_limit: 512m`, `pids_limit: 128`, `/app/uploads:ro` read-only mount.
  - `privacylens-analysis-net` is `internal: true` (zero outbound internet egress).
  - Parser runs in a short-lived subprocess (`python -m app.analyzer.runner`) with `DATABASE_URL`, `REDIS_URL`, and secrets stripped from env, POSIX `setrlimit` caps, and hard wall timeout (`ANALYZER_TIMEOUT_SECONDS`, default `60s`).
- **Bounded DEX parsing (`dex_inspector.py`):** Caps `classes*.dex` count (`≤8`), size (`≤16 MiB/file`), class samples (`≤4000`), prefixes (`≤400`), and evidence items (`≤80`).

## 2. Web & API Hardening
- **Security headers:** `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy: camera=(), microphone=(), geolocation=()`, and `Content-Security-Policy: default-src 'none'; frame-ancestors 'none'` on `/api/*` responses.
- **Rate limiting (`backend/app/core/rate_limit.py`):** Per-IP sliding-window limits on `POST /api/v1/uploads` (`15/min`), `POST /api/v1/auth/{login,register}` (`20/min`), and `POST /api/v1/assistant/ask` (`30/min`), returning `429` with `Retry-After`.
- **CORS:** Explicit allowlist (`CORS_ORIGINS`); wildcard `*` is stripped when `allow_credentials=True`.
- **Safe errors:** Internal stack traces, filesystem paths, and subprocess stderr are withheld from API responses.
- **PDF export (`pdf_generator.py`):** XML-escapes all dynamic text and sanitizes attachment filenames to prevent header injection.
- **SQL injection:** Parameterized SQLAlchemy ORM queries throughout; `LIKE` wildcards escaped in app search.

## 3. Authentication & Authorization
- Salted stdlib `hashlib.scrypt` password hashing (`n=16384, r=8, p=1, dklen=32`) with constant-time `hmac.compare_digest` verification.
- Opaque `secrets.token_urlsafe(32)` session tokens stored SHA-256 hashed in PostgreSQL `sessions` table.
- Delivered via `HttpOnly`, `SameSite=Lax` cookie (`COOKIE_SECURE=true` recommended in HTTPS production).
- Watchlist endpoints require authentication (`401` for guests) and enforce ownership (`403` on cross-user delete).

## 4. Honest Remaining Caveats
- **Container kernel sharing:** Docker containers share the host Linux kernel (WSL2 on Windows) and are not a complete hostile-binary sandbox by themselves. Production internet-facing deployments should pair this worker design with microVM sandboxing (e.g., gVisor, Kata Containers, or Firecracker).
- **Single-instance rate limiter:** Current sliding-window state is in-memory; back it with Redis for multi-replica horizontal scaling.
- **Dev container root user:** `backend` and `frontend` dev containers run as `root` for Windows bind-mount ergonomics; `analyzer-worker` runs non-root (`10001:10001`).
- **Pre-existing transitive npm advisories:** Phase 1 `npm` dependency tree has documented transitive advisories; review carefully before public production builds.
