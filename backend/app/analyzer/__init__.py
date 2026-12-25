"""PrivacyLens Phase 2 — Real Android APK Static Analyzer package.

Modular, evidence-based static inspection using Androguard without ever
installing, launching, importing, or executing uploaded APK binaries.

Strictly scoped to Phase 2:
- Structure & integrity validation
- Metadata extraction (with source/evidence)
- AndroidManifest.xml binary XML parsing
- Declared permissions extraction (no purpose/risk scoring)
- Component extraction (activities, services, receivers, providers)
- Certificate & signing scheme metadata
- SHA-256 fingerprinting
"""

ANALYZER_ENGINE_VERSION = "androguard-phase2"
