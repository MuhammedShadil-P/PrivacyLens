# Contributing to PrivacyLens

Thank you for contributing to PrivacyLens!

## Principles
1. **Evidence first:** Never fabricate permissions, certificates, DEX evidence, SDK detections, or risk scores.
2. **Never execute APKs:** Treat every uploaded APK/DEX archive as untrusted static data.
3. **Clear DEMO separation:** Mark illustrative fixtures with `is_demo=True` / `DEMO` badges.
4. **No secrets in Git:** Never commit `.env`, API keys, passwords, certificates, or private APK files.

## Local Development (Windows PowerShell)
- Use `npm.cmd` (instead of `npm`) and `python` (or `backend\.venv\Scripts\python.exe`).
- Start the 5-service stack: `docker compose up --build`
- Run backend tests: `cd backend; .\.venv\Scripts\python.exe -m pytest`
- Run frontend checks: `cd frontend; npm.cmd run typecheck; npm.cmd test; npm.cmd run build`

Please open a focused pull request describing the change, tests run, and any security/privacy implications.
