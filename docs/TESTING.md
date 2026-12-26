# PrivacyLens — Testing Guide

## Running Automated Tests (Windows PowerShell)

```powershell
# Backend (52 tests: SQLite in-memory + db queue override)
cd backend
.\.venv\Scripts\python.exe -m pytest

# Frontend (typecheck, Vitest unit tests, production build)
cd ..\frontend
npm.cmd run typecheck
npm.cmd test
npm.cmd run build
```

## Test Coverage Summary
- `test_health.py` — root, `/api/v1/health`, security headers, CORS `*` stripping
- `test_settings.py` — theme, experience mode, notifications, validation
- `test_uploads.py` — extension/magic/size/empty/Zip-Slip/ZIP-bomb rejection, SHA-256, safe storage
- `test_apps_and_analyses.py` — catalogue search, SQL wildcard escaping, Play URL validation, `DEMO` separation
- `test_analyzer_phase2.py` — real binary AXML parsing, real X.509 DER cert extraction, malformed/missing manifest, worker crash handling, retry guards, no-report on failure
- `test_intelligence_phase3.py` — catalog known/unknown, purpose matching rules, risk weights, withheld score on `manifest_present=False|None`, no `RiskAssessment` on failed jobs
- `test_phase4_security_intel.py` — DEX fallback & invalid/missing DEX, SDK prefix matching (incl. sibling-namespace FP regression), Clone Watch comparisons, Phase 4 APIs
- `test_phase5_reports.py` — comparison CRUD & diffing, timeline sequential diffs, ReportLab `%PDF-1.` export & headers
- `test_phase6_auth_ai.py` — `scrypt` auth lifecycle, cross-user `403` watchlist boundary, grounded Ask PrivacyLens citations
- `test_phase7_hardening.py` — sliding-window rate limiter `429` + `Retry-After`, API CSP header, `/docs` unaffected
- Frontend Vitest (`validation.test.ts`, `LandingPage.test.tsx`, `ReportDetailPage.test.tsx`)
