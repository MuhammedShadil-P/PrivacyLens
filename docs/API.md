# PrivacyLens — API Reference (`/api/v1`)

Interactive Swagger UI: `http://localhost:8000/docs` · ReDoc: `http://localhost:8000/redoc`

| Group | Method & Path | Description |
|---|---|---|
| **Health** | `GET /api/v1/health` | Service, phase, database, and analyzer availability |
| **Auth** | `POST /api/v1/auth/register` | Create user account & set `HttpOnly` session cookie (`scrypt`) |
| | `POST /api/v1/auth/login` | Sign in with email/password & set session cookie |
| | `POST /api/v1/auth/logout` | Revoke server-side session & clear cookie |
| | `GET /api/v1/auth/me` | Current user profile or `{authenticated: false}` for guests |
| **Uploads** | `POST /api/v1/uploads` | Validate, hash, store `.apk`, and auto-queue Celery analysis |
| | `GET /api/v1/uploads` | List recent uploads & statuses |
| **Analyses** | `GET /api/v1/analyses` | List analyses (`include_demo=true\|false`) |
| | `POST /api/v1/analyses` | Enqueue analysis for existing `apk_file_id` (`202`) |
| | `GET /api/v1/analyses/{id}` | Full report (metadata, permissions, components, certs, intelligence, DEX, SDKs, identity) |
| | `GET /api/v1/analyses/{id}/status` | Live job status, progress, step, duration, safe errors |
| | `POST /api/v1/analyses/{id}/retry` | Re-queue failed/completed real job (`202`) |
| | `GET /api/v1/analyses/{id}/permissions` | Declared permissions (`declared ≠ runtime use`) |
| | `GET /api/v1/analyses/{id}/metadata` | Evidence-backed metadata & provenance |
| | `GET /api/v1/analyses/{id}/intelligence` | Phase 3 purpose matching, risk breakdown, confidence, dual-mode explanations |
| | `GET /api/v1/analyses/{id}/dex` | Phase 4 DEX summary & static code evidence |
| | `GET /api/v1/analyses/{id}/sdks` | Phase 4 detected SDK signatures |
| | `GET /api/v1/analyses/{id}/identity` | Phase 4 App Identity & Clone Watch evaluation |
| **Apps** | `GET /api/v1/apps` | Search catalogue (`q`, `category`, `include_demo`) |
| | `POST /api/v1/apps/play-url-inspect` | Validate Google Play URL & extract package ID (no scraping) |
| **Catalogs** | `GET /api/v1/permissions` | 36-permission neutral catalog (`category`, `q`) |
| | `GET /api/v1/permissions/{name}` | Single permission lookup (honest `is_known: false` fallback) |
| | `GET /api/v1/sdks/catalog` | 21-SDK neutral catalog (`category`, `q`) |
| **Identity** | `GET /api/v1/identity/references` | List registered reference identities (`DEMO` + local) |
| | `POST /api/v1/identity/references` | Add local reference identity (validates 64-hex SHA-256) |
| | `POST /api/v1/identity/compare` | Compare analysis or ad-hoc app against reference(s) |
| **Phase 5** | `POST /api/v1/comparisons` | Compute & persist side-by-side diff (`201`) |
| | `GET /api/v1/comparisons` | List saved comparisons |
| | `GET /api/v1/comparisons/{id}` | Retrieve saved comparison |
| | `DELETE /api/v1/comparisons/{id}` | Delete saved comparison (`204`) |
| | `GET /api/v1/timeline` | List packages with stored builds |
| | `GET /api/v1/timeline/{package_name}` | Chronological build & sequential diff timeline |
| | `GET /api/v1/reports/{id}/pdf` | Download branded ReportLab PDF (`application/pdf`) |
| **Watchlists** | `GET /api/v1/watchlists` | List user's watchlisted apps (`401` if guest) |
| | `POST /api/v1/watchlists` | Add app to watchlist (`401` if guest) |
| | `DELETE /api/v1/watchlists/{id}` | Delete own watchlist entry (`403` for non-owner) |
| **Assistant** | `GET /api/v1/assistant/suggestions` | Suggested grounded questions |
| | `POST /api/v1/assistant/ask` | Grounded local Q&A strictly citing analysis evidence |
| **Settings** | `GET /api/v1/settings` | Platform config & preferences |
| | `PATCH /api/v1/settings` | Update `theme_mode`, `experience_mode`, `notifications_enabled` |
