# PrivacyLens — Deployment Guide

PrivacyLens is deployed live on the **\$0/mo Free Tier**:
- **Frontend (Vercel Hobby):** https://privacy-lens-pi.vercel.app
- **Backend API (Render Free):** https://privacylens-backend-8zm0.onrender.com
- **Database (Render Postgres Free):** `privacylens-db`

## 1. Same-Origin Login Cookies via Vercel `/api` Proxy
`frontend/vercel.json` proxies `/api/(.*)` directly to `https://privacylens-backend-8zm0.onrender.com/api/$1` **before** the SPA catch-all rewrite.

In the Vercel project settings (**Settings → Environment Variables**), ensure:
- `VITE_API_BASE_URL` = `/api/v1`

This makes `HttpOnly; SameSite=Lax; Secure` session cookies (`plens_session` and `plens_guest`) **first-party same-origin** on `privacy-lens-pi.vercel.app`, so login, watchlists, per-user settings, and guest ownership isolation work across modern browsers without weakening `SameSite`.

## 2. Backend & Inline Static Analyzer (Render Free)
`render.yaml` deploys:
- `privacylens-backend` (`plan: free`, non-root Docker image `USER 10001:10001`, health check `/api/v1/health`).
- `QUEUE_BACKEND=inline`, `AUTO_ANALYZE_ON_UPLOAD=true`: runs a single daemon FIFO thread inside the web container processing **strictly one APK job at a time** via the stripped-environment subprocess (`python -m app.analyzer.runner`), capped at `ANALYZER_MAX_MEMORY_MB=380` and `ANALYZER_TIMEOUT_SECONDS=60`.
- `MAX_UPLOAD_SIZE_MB=25` to stay comfortably within free-tier disk and memory limits.
- `CORS_ORIGINS`: set to the exact origin `https://privacy-lens-pi.vercel.app` (never `*`).
- `COOKIE_SECURE`: `"true"`.
- `AI_API_KEY`: optional server-side key (leave blank for grounded local fallback engine).

### Free-Tier Caveats
- **Cold starts:** Render Free web services sleep after ~15 minutes idle and take up to ~55 s to wake. The frontend raises Axios timeout to `65000 ms` and shows a *"Waking the server…"* banner when a request takes >3.5 s.
- **Database 30-day expiry:** Free Render PostgreSQL databases expire **30 days after creation**. Before expiry, either:
  1. Export with `pg_dump` and restore into a persistent free Postgres tier (e.g., Neon or Supabase), then update `DATABASE_URL` in Render; **or**
  2. Upgrade `privacylens-db` to a paid Render Starter Postgres plan.
- **Scaling APKs:** For higher concurrency or hostile public APKs, migrate to a dedicated worker container + shared S3-compatible storage (Cloudflare R2 / AWS S3) + microVM isolation (gVisor/Kata/Firecracker).

## 3. Production Security Checklist
- [x] Non-root Docker image (`USER 10001:10001`).
- [x] HTTPS enforced (`COOKIE_SECURE=true`) + exact `CORS_ORIGINS`.
- [x] Same-origin `/api` proxy configured in `frontend/vercel.json` (`VITE_API_BASE_URL=/api/v1`).
- [x] Per-user / per-guest ownership isolation for uploads, analyses, comparisons, identity references, and settings.
- [x] Ownership enforced before start, retry, and delete operations.
- [x] Automatic removal of raw APK binaries after completed/partial analysis (`AUTO_DELETE_APK_AFTER_ANALYSIS=true`).
- [x] Account controls: password change, password reset token flow (email delivery requires SMTP/Resend), and full account deletion.
- [x] Public Privacy Policy page at `/privacy`.
- [x] Optional error-alert webhook (`ERROR_WEBHOOK_URL`) + database backup script (`scripts/backup_db.ps1`) and opt-in GitHub Actions daily backup workflow (`.github/workflows/db-backup.yml`, activates once `BACKUP_DATABASE_URL` secret is set).
- [x] Real client IP extraction (`CF-Connecting-IP` / `X-Real-IP` / `X-Forwarded-For`) and expanded rate limits.
- [x] Honest `/api/v1/health` reporting `analysis_engine_available` only when the worker/broker is active.
- [ ] Move or upgrade `privacylens-db` before **January 25, 2027** expiry.
- [ ] Configure `BACKUP_DATABASE_URL` secret (and optional `ERROR_WEBHOOK_URL`) in GitHub/Render.
- [ ] No `.env`, credentials, or private APKs committed to Git.
