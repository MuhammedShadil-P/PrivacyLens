# PrivacyLens — Deployment Guide (Prep Only)

PrivacyLens is currently **NOT deployed** to Render or Vercel. This document prepares reproducible deployment steps when you choose to deploy.

## Architecture Split for Cloud Hosting
- **Frontend:** Vercel (`frontend/`, Vite build → `dist/`, SPA rewrites in `frontend/vercel.json`).
- **Backend API, Celery Worker, PostgreSQL, Redis:** Render (`render.yaml`).

## 1. Backend & Worker (Render)
1. Push the repository to GitHub (`main`).
2. Create a Blueprint instance on Render pointing at `render.yaml`.
3. Configure required manual secrets/origins in the Render dashboard:
   - `CORS_ORIGINS`: exact HTTPS origin of your Vercel frontend (no wildcard `*`).
   - `COOKIE_SECURE`: `"true"` (already set in `render.yaml`).
   - `AI_API_KEY`: optional server-side key (leave blank for grounded local engine).
4. **Shared APK storage caveat:** On Render, separate web/worker services do **not** share a local Docker volume automatically. For real cloud APK uploads, configure a shared S3-compatible bucket (e.g., Cloudflare R2 / AWS S3) or attach a shared disk if using a single VM/Docker host.
5. **SQLAlchemy driver note:** Render provides `postgres://...` URLs; convert or verify `postgresql+psycopg://...` in `DATABASE_URL` before launch.

## 2. Frontend (Vercel)
1. Import the GitHub repository in Vercel and set **Root Directory** to `frontend`.
2. Build Command: `npm run build` · Output Directory: `dist`.
3. Set environment variable:
   - `VITE_API_BASE_URL`: `https://<your-render-backend>.onrender.com/api/v1`
4. `frontend/vercel.json` automatically configures SPA fallback routing and browser security headers.

## 3. Production Security Checklist
- [ ] HTTPS enforced on both frontend and backend (`COOKIE_SECURE=true`).
- [ ] No `.env`, credentials, or private APKs committed to Git.
- [ ] Strong unique `POSTGRES_PASSWORD` (managed by host).
- [ ] Redis-backed rate limiting enabled if running multiple backend replicas.
- [ ] MicroVM worker isolation (gVisor/Kata/Firecracker) evaluated before accepting hostile public APKs.
- [ ] Verify `/api/v1/health` returns `status: ok` and `database.status: connected`.
