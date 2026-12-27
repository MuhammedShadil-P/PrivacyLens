# PrivacyLens — Development Status

**Status:** Post-Audit Repair, Security Isolation & Free-Tier Inline Analyzer Ready  
**Last Updated:** 2026-12-27  
**Git Remote:** `https://github.com/MuhammedShadil-P/PrivacyLens.git` (branch `main`)  
**Live Frontend (Vercel Hobby, \$0/mo):** https://privacy-lens-pi.vercel.app  
**Live Backend (Render Free, \$0/mo):** https://privacylens-backend-8zm0.onrender.com/api/v1/health

---

## Recent Fixes Completed
### 1. Live Site Functionality
- **Single-job inline APK analyzer (`backend/app/services/inline_runner.py`):** Runs strictly one job at a time inside the Render web container via the existing stripped-environment isolated subprocess (`app.analyzer.runner`, capped at `380 MB` RAM / `60 s` timeout). Wired into `queue_dispatcher.py`, `main.py` lifespan, and `render.yaml` (`QUEUE_BACKEND=inline`, `AUTO_ANALYZE_ON_UPLOAD=true`).
- **"Start analysis" button:** Added to `UploadPage.tsx` (status card + history rows) and `ReportDetailPage.tsx` for `awaiting_start` jobs.
- **Same-origin login cookies:** Added `/api/(.*)` rewrite to `frontend/vercel.json` targeting Render so `VITE_API_BASE_URL=/api/v1` keeps `HttpOnly; SameSite=Lax; Secure` cookies first-party.
- **Cold-start handling:** Raised `apiClient.ts` timeout from `15 s` to `65 s` and added `<WakeBanner />` showing *"Waking the server…"* for requests lasting >3.5 s.

### 2. Security & Privacy Hardening
- **Per-user & per-guest ownership isolation (`backend/app/core/ownership.py` + Alembic migration `0006`):** Scoped `apk_files`, `analysis_jobs`, `comparisons`, `identity_references`, and `user_preferences` by `owner_key` (`user:<id>` or SHA-256 hashed `guest:<token>` via HttpOnly `plens_guest` cookie). `is_demo=True` remains shared read-only.
- **Write & delete authorization:** Enforced ownership before `start`, `retry`, `delete` on uploads, analyses, comparisons, and custom identity references (with `DELETE` endpoints added where missing). Visitors' custom identity references no longer pollute or match other visitors' comparisons.
- **Per-user settings:** `user_preferences` is now keyed per user/guest instead of a single shared `"default"` row.
- **Real client IP & expanded rate limits:** Added `extract_client_ip()` checking proxy headers (`cf-connecting-ip`, `true-client-ip`, `x-real-ip`, leftmost valid `x-forwarded-for`). Added rate limits for `analyses`, `comparisons`, `pdf`, and `identity` routes.
- **Non-root backend container:** Added `USER 10001:10001` (`appuser`) to `backend/Dockerfile`.
- **Frontend production dependencies:** Upgraded `react-router-dom@^7.18.8` and `zod@^4.6.7` (with a lightweight typed `createZodResolver` helper in `frontend/src/schemas/validation.ts`); `npm audit --omit=dev` now reports **0 vulnerabilities** (dev-only transitive advisories remain in tooling packages).

### 3. Honest Health Check & Copy Cleanup
- **`GET /api/v1/health`:** Reports `analysis_engine_available: true` only when the inline worker thread is running or the Celery Redis broker responds to `PING`; otherwise `false`.
- **Removed stale phase labels:** Cleaned `"Phase 1"`–`"Phase 6"` text across frontend pages, footer, validation messages, `DemoBadge`, settings, health check, and services.
- **Updated docs:** Refreshed `README.md`, `docs/DEPLOYMENT.md`, and `DEVELOPMENT_STATUS.md`.

### 4. Ready for Real Users
- **Automatic APK binary removal & manual delete:** `AUTO_DELETE_APK_AFTER_ANALYSIS=true` deletes raw `.apk` files immediately after completed/partial analysis (retaining SHA-256 and report findings; retry returns `410 Gone` with re-upload guidance). Manual **Delete** buttons added to `UploadPage.tsx` and `ReportDetailPage.tsx`.
- **Account controls:** Added `POST /auth/password/change` (revokes other sessions), `POST /auth/password/reset-request` & `/reset-confirm` (single-use SHA-256 hashed tokens, non-enumerating responses; email delivery requires SMTP/Resend), and `DELETE /auth/account` (removes DB records and disk binaries).
- **Privacy Policy page (`/privacy`):** Plain-language disclosure of stored data, retention, auto-removal, guest/account scoping, and January 25, 2027 free-tier DB expiry notice.
- **Clear upload states:** Standardized human-friendly labels (`Waiting to start`, `Waiting in queue`, `Analysing…`, `Failed` with reason, `Done`, `Done (with notes)`).
- **Error monitoring & DB backups:** Added optional `ERROR_WEBHOOK_URL` alert hook in `backend/app/core/exceptions.py`, PowerShell backup script (`scripts/backup_db.ps1`), and opt-in daily backup workflow (`.github/workflows/db-backup.yml`).
- **Tests:** 66/66 backend `pytest` tests and 8/8 frontend `vitest` tests pass.

### 5. Focused Security Audit & Hardening Phase
- **CSRF Origin / Referer / Sec-Fetch-Site guard (`backend/app/core/csrf.py`):** Rejects untrusted cross-site mutating requests on `/api/*` with `403 csrf_origin_rejected`; preserves same-origin proxy (Vercel `/api` → Render) and `CORS_ORIGINS`.
- **Cookie clearing hardening (`backend/app/core/auth.py`, `auth.py`):** Matches `secure=settings.cookie_secure` when clearing `plens_session` and clears `plens_guest` on logout/account deletion for shared-browser safety.
- **Worker cross-tenant leak fixed (`backend/app/analyzer/worker.py`):** Scoped worker-side `IdentityReference` matching to `is_demo=True` or `job.owner_key` only (previously queried all references across tenants).
- **Public catalog isolation (`backend/app/services/app_service.py`):** Restricted `/apps` and `/apps/play-url-inspect` to `is_demo=True` or `PUBLIC_CATALOG` records only.
- **APK subprocess & Docker hardening (`worker.py`, `runner.py`, `docker-compose.yml`):** Added `cwd=tmp_dir`, `close_fds=True`, `TMPDIR`/`TEMP`/`TMP` isolation, symlink/regular-file checks, 32 MiB output ceiling, `RLIMIT_NOFILE=64`, `umask(0o077)`, `no-new-privileges`, `cap_drop: ALL` on `backend`, and replaced stale `phase-6` compose default.
- **Cloud APK Architecture Blueprint:** Added `docs/CLOUD_ARCHITECTURE.md` (zero paid infrastructure changes).

### 6. Production Bug Fixes & High-Impact Upgrades
- **Spoof-resistant rate limiting & per-email login limit:** Updated `backend/app/core/rate_limit.py` so arbitrary spoofed `X-Real-IP` / `X-Forwarded-For` headers are ignored unless `TRUSTED_PROXY_HEADER` is configured (or rightmost `X-Forwarded-For` hop in production). Added per-email rate limits on `POST /auth/login` and `POST /auth/password/reset-request`.
- **Startup crash recovery (`backend/app/services/inline_runner.py`):** Resets stuck `processing` jobs to `queued` and re-enqueues all pending `queued` jobs automatically on server startup.
- **Guest → User migration (`backend/app/core/ownership.py`):** Automatically transfers guest uploads, analyses, comparisons, custom identity refs, and preferences to the user on `POST /auth/register` and `POST /auth/login`.
- **Password reset email (Resend) & capability gating:** Added `backend/app/services/email_service.py` and `GET /auth/capabilities`. Hides the Reset tab on `/login` automatically until `RESEND_API_KEY` and `EMAIL_FROM` are configured.
- **Real AI in Ask PrivacyLens:** Calls configured OpenAI-compatible provider (`AI_API_KEY` / `AI_MODEL` / `AI_API_BASE_URL`) sending ONLY structured report data, with automatic fallback to the local grounded engine.
- **"What should I do?" action checklist:** Added tailored plain-language guidance to `ReportDetailPage.tsx`.
- **One-click "Try a sample APK":** Added `POST /api/v1/uploads/sample` generating a harmless synthetic APK run through the real upload → worker → auto-delete → report flow, plus UI button on `UploadPage.tsx`.
- **Playwright E2E spec:** Added `frontend/playwright.config.ts` and `frontend/e2e/privacylens.spec.ts` (signup → sample APK → live report → PDF download → account cleanup).

## Honest Remaining Items / Manual Steps
- **Vercel env var:** Confirm `VITE_API_BASE_URL` is set to `/api/v1` in Vercel Project Settings so requests go through the new `/api` proxy (same-origin cookies).
- **Render Postgres 30-day expiry:** Free Render Postgres expires 30 days after creation; migrate to a persistent free Postgres provider (e.g., Neon/Supabase) or upgrade before expiry.
- **Container sandbox:** Docker/inline subprocess shares the host Linux kernel; use microVM isolation (gVisor/Kata/Firecracker) before accepting hostile public APKs at scale.
- **Rate limiter:** In-memory per instance; back with Redis if running multiple backend replicas.
