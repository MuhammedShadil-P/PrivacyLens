# PrivacyLens — Roadmap

- **Phase 0 (Done):** Host environment inspection & GitHub repository connection.
- **Phase 1 (Done — `2412057`):** Modular monolith, Apple-inspired UI, themes, 4-card landing page, upload intake, search, Play URL inspector, PostgreSQL + Docker Compose.
- **Phase 2 (Done — `4e0db45`):** Real Androguard `4.1.4` static APK analyzer inside an isolated non-root worker (`10001:10001`, read-only FS, internal network).
- **Phase 3 (Done — `e5ca50c`):** Celery + Redis queue, 36-permission neutral catalog, contextual purpose matcher, explainable deterministic risk/confidence engine, global Simple/Advanced Mode.
- **Phase 4 (Done — `27c7bca`):** Bounded static DEX inspector, 21-SDK signature detector (sibling-namespace FP fixed), App Identity & Clone Watch.
- **Phase 5 (Done — `e45c771`):** Comparison Studio (saved PostgreSQL diffs), Privacy Timeline (sequential diffs + Recharts), ReportLab PDF report export & Print view.
- **Phase 6 (Done — `7e5fab9`):** Hybrid guest + registered accounts (`scrypt` + HttpOnly hashed sessions), ownership-enforced Watchlists, `/settings`, grounded **Ask PrivacyLens** fallback assistant.
- **Phase 7 (Done — `39d98b9`):** Sliding-window rate limiting, `/api/*` CSP header, `SECURITY.md`, `THREAT_MODEL.md`, `API.md`, `TESTING.md`, `ROADMAP.md`, hardening tests.
- **Phase 8 (Done):** Release & deployment preparation (`render.yaml`, `frontend/vercel.json`, `frontend/Dockerfile.prod`, `docs/DEPLOYMENT.md`, `LICENSE`, `CONTRIBUTING.md`). **Not deployed yet** — ready whenever you choose to connect Render & Vercel.
