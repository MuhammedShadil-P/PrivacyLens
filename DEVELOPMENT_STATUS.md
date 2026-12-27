# PrivacyLens — Development Status

**Status:** Full-Project Independent Audit & Repair Complete (**Phases 0–8 Implemented; Live on Vercel + Render Free Tier**)  
**Last Updated:** 2026-12-26  
**Git Remote:** `https://github.com/MuhammedShadil-P/PrivacyLens.git` (branch `main`)  
**Live Frontend (Vercel Hobby, \$0/mo):** https://privacy-lens-pi.vercel.app  
**Live Backend (Render Free, \$0/mo):** https://privacylens-backend-8zm0.onrender.com/api/v1/health

---

## Bugs & Inconsistencies Found and Fixed During Full Audit
1. **Stale `riskBadgeTone()` mapping (`frontend/src/lib/utils.ts`):** Previously only mapped legacy `low`/`moderate`/`elevated`/`high`, causing Phase 3+ statuses (`informational`, `review_recommended`, `high_sensitivity`, `insufficient_evidence`) to display `"Queued (Phase 1)"`. Fixed to map all active engine statuses cleanly.
2. **Dashboard chart & recent analyses bugs (`frontend/src/pages/DashboardPage.tsx`):**
   - Bar chart color helper missed `high_sensitivity`/`review_recommended`/`informational` (rendered plain purple). Fixed.
   - Recent Analyses showed `"Uploaded APK (Queued)"` and `"Queued"` even for completed real analyses. Now displays actual `app_label`/`original_filename` and `risk_score`/`status`.
   - Chart labels stripped `" (DEMO)"` / `" Demo"` cleanly.
   - Updated stale Phase 1/2 copy.
3. **Missing category filters (`frontend/src/pages/SearchPage.tsx`):** Added `Calculator`, `Photography`, and `Navigation` filter pills so the 3 Master Spec demo apps can be filtered.
4. **Missing mobile Experience Mode toggle (`frontend/src/layouts/AppLayout.tsx`):** Added `<ExperienceModeToggle />` inside the mobile drawer (`<lg`) so mobile/tablet users can toggle Simple ↔ Advanced Mode.
5. **ZIP symlink defense-in-depth (`backend/app/core/security.py`, `backend/app/analyzer/validator.py`):** Added `_is_symlink_member()` rejecting POSIX symlink entries inside uploaded ZIP/APK archives.
6. **Stale phase labels & honest free-tier upload state:** Updated `LandingPage.tsx`, `UploadPage.tsx`, `ApkDropzone.tsx`, `ReportDetailPage.tsx`, `AppLayout.tsx`, `app_service.py`, `upload_service.py`, and `README.md` (`MANUAL_START_NOTE` for `AUTO_ANALYZE_ON_UPLOAD=false` on free-tier hosting).

## Honest Remaining Caveats
- **Cloud APK background worker:** Disabled on the free Render tier (workers cost \$7/mo and separate web/worker services need S3/R2 shared storage). Real APK parsing runs locally via Docker Compose.
- **Cross-origin cookies:** `SameSite=Lax` HttpOnly cookies work cleanly on local `http://localhost:5173` (same-origin proxy) and same-parent-domain deployments (`app.x.com` / `api.x.com`). Across `vercel.app` and `onrender.com`, browsers may block third-party `SameSite=Lax` session cookies on `/login` & `/watchlists` unless moved to a custom domain or `SameSite=None; Secure` + CSRF token.
- **Render free-tier limits:** Web service sleeps after ~15 min idle (~50s cold start); free PostgreSQL expires after 30 days.
- **Container sandbox:** Docker shares the host Linux kernel; pair with microVM isolation (gVisor/Kata/Firecracker) for internet-facing hostile APK parsing.
- **Rate limiter:** In-memory per-instance; back with Redis for multi-replica horizontal scaling.
- **Multi-tenant scoping:** Analyses/uploads are currently shared in a single workspace (guest-friendly); watchlists enforce strict `user_id` ownership (`401`/`403`).
- **Transitive npm audit advisories:** Pre-existing transitive advisories from Phase 1 (`recharts@2.x` deprecation) remain non-blocking.
