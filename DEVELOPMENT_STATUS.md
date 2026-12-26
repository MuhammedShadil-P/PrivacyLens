# PrivacyLens — Development Status

**Current Phase:** Phase 8 — Release & Deployment Prep (**All Phases 0–8 Complete Locally; Not Deployed**)  
**Last Updated:** 2026-12-26  
**Git Remote:** `https://github.com/MuhammedShadil-P/PrivacyLens.git` (branch `main`)  
**Deployment Status:** Not deployed (Render/Vercel prep files committed; awaiting your instruction if/when you want to deploy)

---

## Completed Phases (Pushed to `origin/main`)
| Phase | Commit | Summary |
|---|---|---|
| Phase 0 | — | Windows environment & Docker verification, GitHub remote configured |
| Phase 1 | `2412057` | Modular monolith, design system, themes, 4-card landing page, upload intake, search, Play URL inspector, PostgreSQL + Docker Compose |
| Phase 2 | `4e0db45` | Isolated non-root Androguard `4.1.4` static APK analyzer (binary AXML, permissions, components, X.509 certs, SHA-256) |
| Phase 3 | `e5ca50c` | Celery + Redis queue, 36-permission catalog, contextual purpose matcher, deterministic risk/confidence engine, global Simple/Advanced Mode |
| Phase 4 | `27c7bca` | Bounded static DEX inspector, 21-SDK signature detector, App Identity & Clone Watch |
| Phase 5 | `e45c771` | Comparison Studio (saved PostgreSQL diffs), Privacy Timeline (sequential diffs + Recharts), ReportLab PDF export & Print |
| Phase 6 | `7e5fab9` | Hybrid guest + registered accounts (`scrypt` + HttpOnly hashed sessions), ownership-enforced Watchlists, `/settings`, grounded Ask PrivacyLens |
| Phase 7 | `39d98b9` | Sliding-window rate limiting, `/api/*` CSP header, `SECURITY.md`, `THREAT_MODEL.md`, `API.md`, `TESTING.md`, `ROADMAP.md` |
| Phase 8 | *this commit* | `render.yaml`, `frontend/vercel.json`, `frontend/Dockerfile.prod`, `docs/DEPLOYMENT.md`, `LICENSE`, `CONTRIBUTING.md` |

## Key Known Production Caveats (Documented Honestly)
- **Shared storage on Render:** Separate web & worker services need S3-compatible object storage (e.g., R2/S3) or a shared disk for real cloud APK uploads.
- **SQLAlchemy URL scheme:** Convert Render's `postgres://` URL to `postgresql+psycopg://` if needed.
- **Container sandbox:** Docker shares the host kernel; evaluate microVM isolation (gVisor/Kata/Firecracker) for internet-facing hostile APK parsing.
- **Rate limiter:** Current sliding-window limiter is in-memory; back with Redis for multi-replica prod scaling.
- **Not yet deployed:** Zero live deployments performed.
