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

## Honest Remaining Items / Manual Steps
- **Vercel env var:** Confirm `VITE_API_BASE_URL` is set to `/api/v1` in Vercel Project Settings so requests go through the new `/api` proxy (same-origin cookies).
- **Render Postgres 30-day expiry:** Free Render Postgres expires 30 days after creation; migrate to a persistent free Postgres provider (e.g., Neon/Supabase) or upgrade before expiry.
- **Container sandbox:** Docker/inline subprocess shares the host Linux kernel; use microVM isolation (gVisor/Kata/Firecracker) before accepting hostile public APKs at scale.
- **Rate limiter:** In-memory per instance; back with Redis if running multiple backend replicas.
