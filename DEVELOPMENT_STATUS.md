# PrivacyLens — Development Status

**Current Phase:** Phase 1 — Foundation (**Audited, Defects Fixed & Verified**)  
**Last Updated:** 2026-12-25  
**Git Remote:** `https://github.com/MuhammedShadil-P/PrivacyLens.git` (branch `main`, preserved; **NOT pushed yet**)  
**Deployment Status:** Not deployed (Render/Vercel deferred until approved)

---

## Independent Phase 1 Audit Summary (Quality Gate)

| Area | Status | Evidence Summary |
|---|---|---|
| Git hygiene & secret scan | **PASS** | `.env`, `backend/.env`, `frontend/.env`, `*.apk`, `backend/uploads/*`, `.venv/`, `node_modules/`, `dist/` all gitignored; `0` hardcoded secrets across `107` trackable files; remote `origin` intact. |
| Frontend pages, routing, themes & lazy splitting | **PASS** | Landing, Dashboard, Upload, Search, Play URL Inspector, Sample Reports, Report Detail, and Light/Dark/System themes verified; `React.lazy()` + `manualChunks` reduced entry chunk from `875.82 kB` → `45.68 kB` (`14.83 kB` gzip) with zero chunk warnings. |
| Backend API, validation, CORS & headers | **PASS** | All endpoints return proper status codes (`200`/`201`/`400`/`404`/`413`/`422`); `/docs` & `/openapi.json` live; CORS rejects unknown origins (`400`) and strips `*`; `X-Request-ID`, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy` active; LIKE wildcard `%` escaped (`?q=%` → `0`). |
| APK upload security (static intake only) | **PASS (with Phase 2 caveat)** | Enforces `.apk` extension, empty rejection, `MAX_UPLOAD_SIZE_MB` limit, early `Content-Length` guard (`413`), partial-chunk-safe ZIP magic header, **metadata-only ZIP central directory inspection** (rejects corrupt archives, empty ZIPs, Zip-Slip `../`/`\`/absolute/drive paths, excessive entry counts `>50k`, uncompressed `>2 GiB`, ZIP-bomb ratio `>100:1`), temp-file atomic `os.replace`, DB-rollback cleanup, UUID filename, `0600` file mode, `/app/uploads` `0700`, streaming SHA-256. Never executes APKs. |
| Database schema & persistence | **PASS** | `14` tables (`alembic_version` + `13` foundation tables), `13` foreign keys, Alembic `compare_metadata` drift check **`DIFF_COUNT: 0`**, all seeded rows marked `is_demo = true`; `theme_mode` persistence verified across full `postgres` + `backend` restart (`18s` recovery). |
| Docker runtime & resources | **WARNING** | `postgres` and `backend` are **Up (healthy)**; `frontend` (`VITE v6.4.6`) is serving updated `ApkDropzone.tsx` and proxying `/api/v1/health` (`status: ok`, `db: connected`) cleanly, though the running container hit its old `5s` healthcheck timeout after restart (`docker-compose.yml` tuned to `timeout: 10s`, `interval: 20s`, `start_period: 60s`, `--spider`). Zero secrets embedded in images; stack RAM `~274 MiB / 2.79 GiB` (`9.6%`); backend idle CPU cut from `50.71%` → `10.63%` via `--reload-dir app`; startup race fixed with PostgreSQL retry loop in `entrypoint.sh`. **Warning:** dev `backend` and `frontend` containers run as `uid=0(root)` (standard dev bind-mount trade-off; must use non-root `USER` + read-only FS in production/Phase 2 workers). |
| Automated tests & builds | **PASS** | Backend pytest: **18/18 passed** (`25.69s`); Frontend Vitest: **6/6 passed**; `tsc -b --noEmit`: `0` errors; `vite build`: clean code-split output. |
| npm dependencies & audit | **WARNING** | `npm.cmd install` previously reported `11` transitive vulnerability advisories and deprecation notices (`recharts@2.x`, `whatwg-encoding`); review before production deployment. |
| Phase 2 features | **NOT VERIFIED / OUT OF SCOPE** | Real APK manifest parsing, DEX inspection, risk scoring, SDK detection, clone indicators, AI explanations, PDF export, and user auth are intentionally unimplemented. |

## Defects Discovered & Fixed During Audit
1. **ZIP magic-byte-only validation** (`backend/app/core/security.py`, `backend/app/services/upload_service.py`) — Added metadata-only `inspect_zip_archive_safety()` rejecting malformed archives, empty ZIPs, Zip-Slip member paths (`..`, `\`, `/`, drive letters), extreme entry counts, uncompressed size > `2 GiB`, and ZIP-bomb ratios > `100:1`. Added honest notes that ZIP validity ≠ APK validity/safety.
2. **Upload temp-file / DB-rollback leak & chunk-header edge case** (`upload_service.py`) — Switched to `tempfile.mkstemp()` + atomic `os.replace()`, buffered header bytes across partial chunks, and added rollback file cleanup.
3. **Missing `Content-Length` pre-check** (`backend/app/main.py`) — Added early HTTP `413` guard on `POST /api/v1/uploads` before request buffering.
4. **`list_uploads` job ordering** (`upload_service.py`) — Picks latest job (`max(..., key=lambda j: j.created_at)`) instead of `[0]`.
5. **SQL `LIKE` wildcard injection (`?q=%` returned all 4 apps)** (`backend/app/services/app_service.py`) — Escaped `\`, `%`, `_` with `escape="\\"`.
6. **Missing security headers & CORS wildcard guard** (`main.py`, `config.py`) — Added `Referrer-Policy` and `Permissions-Policy`; stripped `*` from `cors_origin_list` when credentials are enabled.
7. **Backend startup race on simultaneous restart** (`backend/entrypoint.sh`) — Added bounded 30s PostgreSQL readiness retry loop before `alembic upgrade head`.
8. **Backend idle CPU (~50.7%)** (`backend/entrypoint.sh`) — Scoped Uvicorn reload watcher with `--reload-dir app` (dropped idle CPU to `10.63%`).
9. **Upload directory permissions** (`backend/entrypoint.sh`) — Set `chmod 700 /app/uploads` (`drwx------`).
10. **Duplicate upload UX bug** (`ApkDropzone.tsx`, `UploadPage.tsx`) — Cleared `selectedFile` cleanly via `resetSignal` after successful upload and updated security guardrail copy honestly.
11. **Oversized frontend bundle (`875.82 kB` single chunk)** (`App.tsx`, `vite.config.ts`) — Added `React.lazy()` + `Suspense` route splitting and `manualChunks` (`index` now `45.68 kB` / `14.83 kB` gzip).
12. **Documentation mismatch** (`README.md`) — Updated backend test command to use `backend\.venv\Scripts\python.exe -m pytest`.
13. **Expanded test coverage** (`test_uploads.py`, `test_apps_and_analyses.py`, `test_health.py`) — Grew backend suite from `11` → `18` passing tests.

## Known Remaining Limitations
- Non-root `USER` in `backend`/`frontend` Dockerfiles deferred to production hardening (Phase 2/deployment) to avoid Windows host bind-mount UID issues in local dev.
- Transitive `npm` audit warnings (`11` reported at install) and `recharts@2.x` deprecation notice remain for future dependency upgrade pass.
- No rate limiting on `POST /api/v1/uploads` yet (add before public deployment on Render).
- Starlette/AnyIO deprecation warning in pytest and React Router v7 future flag warnings in Vitest are cosmetic.
- Real APK analysis engine is Phase 2 (not started).

## Next Phase (Awaiting Approval)
**Phase 2 — Isolated Static APK Analysis Engine** (only after your approval).
