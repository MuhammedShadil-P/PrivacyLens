"""Idempotent seed script inserting clearly labeled DEMO records for Phase 1."""

from datetime import datetime, timedelta, timezone
import json
import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.logging import configure_logging
from app.database.session import SessionLocal
from app.intelligence.explanations import build_dual_mode_explanations
from app.intelligence.risk_engine import evaluate_privacy_intelligence
from app.models import (
    AnalysisJob,
    AnalysisResult,
    Application,
    DeclaredPermission,
    IdentityReference,
    Report,
    RiskAssessment,
    SDKDetection,
    UserPreference,
    VersionHistory,
)

logger = logging.getLogger("privacylens.seed")

DEMO_DISCLAIMER = (
    "DEMONSTRATION DATA ONLY — This record is an illustrative sample generated "
    "to showcase the PrivacyLens report format. It is NOT derived from real APK parsing. "
    "A permissions list alone never proves an application is malicious."
)

DEMO_APPS = [
    {
        "package_name": "com.demo.simplecalculator",
        "name": "Simple Calculator (DEMO)",
        "developer_name": "Numera Labs (DEMO)",
        "category": "Calculator",
        "description": "Illustrative basic calculator demonstrating an unexpected contacts permission declaration for human review.",
        "play_store_url": "https://play.google.com/store/apps/details?id=com.demo.simplecalculator",
        "icon_accent": "rose",
        "version_name": "1.1.0",
        "version_code": 110,
        "min_sdk": 24,
        "target_sdk": 34,
        "risk_score": 52.0,
        "risk_level": "review_recommended",
        "summary": "DEMO sample illustrating why a basic calculator declaring READ_CONTACTS warrants closer review (not proof of malice).",
        "rationale": "Illustrative example generated with the deterministic rule engine against a Calculator category context.",
        "days_ago": 1,
        "permissions": [
            ("android.permission.VIBRATE", "Other special capabilities", "normal", "Provides subtle haptic feedback on button taps.", False),
            ("android.permission.READ_CONTACTS", "Contacts", "dangerous", "Reads saved contacts — unusual for a basic calculator.", True),
            ("android.permission.INTERNET", "Network", "normal", "Opens network connections.", False),
        ],
        "sdks": [],
        "versions": [
            ("1.0.0", 100, "Offline calculator baseline (DEMO)", 1, 2.0),
            ("1.1.0", 110, "Added illustrative unexpected contacts declaration (DEMO)", 3, 52.0),
        ],
    },
    {
        "package_name": "com.demo.photoeditor",
        "name": "Photo Editor (DEMO)",
        "developer_name": "LumenCraft Studio (DEMO)",
        "category": "Photography",
        "description": "Illustrative photo editing and camera filter application demonstrating potentially relevant camera and media permissions.",
        "play_store_url": "https://play.google.com/store/apps/details?id=com.demo.photoeditor",
        "icon_accent": "violet",
        "version_name": "3.2.0",
        "version_code": 320,
        "min_sdk": 26,
        "target_sdk": 34,
        "risk_score": 28.0,
        "risk_level": "informational",
        "summary": "DEMO sample showing how camera and photo library access align naturally with a Photography editor.",
        "rationale": "Illustrative example generated with the deterministic rule engine against a Photography category context.",
        "days_ago": 2,
        "permissions": [
            ("android.permission.CAMERA", "Camera", "dangerous", "Takes photos directly inside the editor.", True),
            ("android.permission.READ_MEDIA_IMAGES", "Storage and media", "dangerous", "Opens photos from your gallery for editing.", False),
            ("android.permission.WRITE_EXTERNAL_STORAGE", "Storage and media", "dangerous", "Saves edited images on older Android versions.", False),
        ],
        "sdks": [],
        "versions": [
            ("3.0.0", 300, "Core editor release (DEMO)", 2, 16.0),
            ("3.2.0", 320, "Added Android 13 media permission (DEMO)", 3, 28.0),
        ],
    },
    {
        "package_name": "com.demo.navigationapp",
        "name": "Navigation Application (DEMO)",
        "developer_name": "WayFinder Maps (DEMO)",
        "category": "Navigation",
        "description": "Illustrative turn-by-turn GPS maps and navigation app demonstrating relevant location and foreground service declarations.",
        "play_store_url": "https://play.google.com/store/apps/details?id=com.demo.navigationapp",
        "icon_accent": "emerald",
        "version_name": "5.4.0",
        "version_code": 540,
        "min_sdk": 26,
        "target_sdk": 34,
        "risk_score": 38.0,
        "risk_level": "review_recommended",
        "summary": "DEMO sample showing how precise location aligns with Navigation while remaining high-sensitivity.",
        "rationale": "Illustrative example generated with the deterministic rule engine against a Navigation category context.",
        "days_ago": 2,
        "permissions": [
            ("android.permission.ACCESS_FINE_LOCATION", "Location", "dangerous", "Provides exact GPS position for turn-by-turn directions.", True),
            ("android.permission.ACCESS_COARSE_LOCATION", "Location", "dangerous", "Provides approximate location for map centering.", False),
            ("android.permission.FOREGROUND_SERVICE", "Other special capabilities", "normal", "Keeps active navigation alerts running.", False),
            ("android.permission.POST_NOTIFICATIONS", "Notifications", "dangerous", "Displays turn-by-turn guidance alerts.", False),
            ("android.permission.INTERNET", "Network", "normal", "Loads map tiles and live traffic data.", False),
        ],
        "sdks": [],
        "versions": [
            ("5.1.0", 510, "Maps baseline (DEMO)", 4, 24.0),
            ("5.4.0", 540, "Added Android 13 notifications declaration (DEMO)", 5, 38.0),
        ],
    },
    {
        "package_name": "com.demo.weatherflow",
        "name": "WeatherFlow Demo",
        "developer_name": "Skyline Labs (DEMO)",
        "category": "Weather",
        "description": "Illustrative forecast app requesting location and notification access for local alerts.",
        "play_store_url": "https://play.google.com/store/apps/details?id=com.demo.weatherflow",
        "icon_accent": "violet",
        "version_name": "2.4.1",
        "version_code": 241,
        "min_sdk": 24,
        "target_sdk": 34,
        "risk_score": 48.0,
        "risk_level": "moderate",
        "summary": "DEMO sample illustrating how location-dependent utility apps declare coarse/fine location alongside an analytics SDK.",
        "rationale": "Moderate illustrative indicator driven by background-capable location and advertising ID declarations in this demo fixture.",
        "days_ago": 1,
        "permissions": [
            ("android.permission.INTERNET", "Network", "normal", "Allows network requests to retrieve weather forecasts.", False),
            ("android.permission.ACCESS_COARSE_LOCATION", "Location", "dangerous", "Estimates approximate location for regional weather.", True),
            ("android.permission.ACCESS_FINE_LOCATION", "Location", "dangerous", "Provides precise GPS location for hyperlocal alerts.", True),
            ("android.permission.POST_NOTIFICATIONS", "Notifications", "dangerous", "Displays severe weather notifications.", False),
            ("com.google.android.gms.permission.AD_ID", "Identifiers", "normal", "Accesses the advertising identifier for ad attribution.", True),
        ],
        "sdks": [
            ("Firebase Analytics (Demo)", "Analytics", "Google", "Illustrative usage-event telemetry SDK."),
            ("AdMob Banner (Demo)", "Advertising", "Google", "Illustrative mobile advertising SDK."),
        ],
        "versions": [
            ("2.2.0", 220, "Initial illustrative snapshot", 4, 41.0),
            ("2.3.0", 230, "Added advertising ID declaration in DEMO timeline", 5, 46.0),
            ("2.4.1", 241, "Current DEMO baseline", 5, 48.0),
        ],
    },
    {
        "package_name": "com.demo.notespark",
        "name": "NoteSpark Demo",
        "developer_name": "ClearInk Studio (DEMO)",
        "category": "Productivity",
        "description": "Minimal offline-first markdown notes example with a small permission footprint.",
        "play_store_url": "https://play.google.com/store/apps/details?id=com.demo.notespark",
        "icon_accent": "emerald",
        "version_name": "1.9.0",
        "version_code": 190,
        "min_sdk": 26,
        "target_sdk": 35,
        "risk_score": 16.0,
        "risk_level": "low",
        "summary": "DEMO sample showing a privacy-minimal productivity app declaring only standard storage/biometric capabilities.",
        "rationale": "Low illustrative indicator because this demo fixture contains no sensitive tracking permissions or ad SDKs.",
        "days_ago": 3,
        "permissions": [
            ("android.permission.USE_BIOMETRIC", "Security", "normal", "Supports local fingerprint or face unlock for private notes.", False),
            ("android.permission.VIBRATE", "Device", "normal", "Provides subtle haptic feedback on note interactions.", False),
            ("android.permission.RECEIVE_BOOT_COMPLETED", "System", "normal", "Reschedules local note reminders after device restart.", False),
        ],
        "sdks": [
            ("SQLCipher Local (Demo)", "Security", "Zetetic", "Illustrative encrypted local database library."),
        ],
        "versions": [
            ("1.7.0", 170, "Local notes baseline (DEMO)", 2, 14.0),
            ("1.9.0", 190, "Added local reminder scheduling (DEMO)", 3, 16.0),
        ],
    },
    {
        "package_name": "com.demo.pulsefit",
        "name": "PulseFit Tracker Demo",
        "developer_name": "Northstar Health (DEMO)",
        "category": "Health & Fitness",
        "description": "Illustrative workout and step tracker declaring body sensor, location, and Bluetooth permissions.",
        "play_store_url": "https://play.google.com/store/apps/details?id=com.demo.pulsefit",
        "icon_accent": "amber",
        "version_name": "4.1.2",
        "version_code": 412,
        "min_sdk": 26,
        "target_sdk": 34,
        "risk_score": 64.0,
        "risk_level": "elevated",
        "summary": "DEMO sample demonstrating why health and wearable apps warrant clear plain-language permission explanations.",
        "rationale": "Elevated illustrative indicator due to combined location, body sensor, and wearable Bluetooth declarations in this demo fixture.",
        "days_ago": 5,
        "permissions": [
            ("android.permission.INTERNET", "Network", "normal", "Syncs workout history with cloud account storage.", False),
            ("android.permission.BODY_SENSORS", "Health", "dangerous", "Reads heart-rate and physiological sensor data.", True),
            ("android.permission.ACTIVITY_RECOGNITION", "Health", "dangerous", "Detects walking, running, and cycling activity.", True),
            ("android.permission.ACCESS_FINE_LOCATION", "Location", "dangerous", "Maps outdoor running routes using GPS.", True),
            ("android.permission.BLUETOOTH_CONNECT", "Connectivity", "dangerous", "Connects to paired fitness watches and bands.", True),
            ("android.permission.POST_NOTIFICATIONS", "Notifications", "dangerous", "Sends workout and hydration reminders.", False),
        ],
        "sdks": [
            ("Amplitude Events (Demo)", "Analytics", "Amplitude", "Illustrative product-usage analytics SDK."),
            ("Sentry Crash Reporter (Demo)", "Diagnostics", "Sentry", "Illustrative crash and performance monitoring SDK."),
            ("Wearable Sync Kit (Demo)", "Connectivity", "Northstar", "Illustrative companion device sync library."),
        ],
        "versions": [
            ("3.8.0", 380, "Core workout tracker (DEMO)", 4, 52.0),
            ("4.0.0", 400, "Added wearable Bluetooth sync (DEMO)", 5, 60.0),
            ("4.1.2", 412, "Added hydration notifications (DEMO)", 6, 64.0),
        ],
    },
    {
        "package_name": "com.demo.quickflashlight",
        "name": "BrightTorch Utility Demo",
        "developer_name": "GenericTools (DEMO)",
        "category": "Tools",
        "description": "Illustrative over-privileged utility example demonstrating permissions unexpected for a simple tool.",
        "play_store_url": "https://play.google.com/store/apps/details?id=com.demo.quickflashlight",
        "icon_accent": "rose",
        "version_name": "1.2.8",
        "version_code": 128,
        "min_sdk": 23,
        "target_sdk": 33,
        "risk_score": 81.0,
        "risk_level": "high",
        "summary": "DEMO educational example illustrating unexpected permissions relative to an app's stated purpose.",
        "rationale": "High illustrative indicator: contacts, SMS metadata, and precise location are unexpected for a flashlight utility in this DEMO record. Permissions alone do not prove malice, but merit closer review.",
        "days_ago": 7,
        "permissions": [
            ("android.permission.CAMERA", "Hardware", "dangerous", "Controls camera flash LED hardware.", True),
            ("android.permission.INTERNET", "Network", "normal", "Opens network connections for remote content or ads.", False),
            ("android.permission.READ_CONTACTS", "Personal Data", "dangerous", "Reads stored contacts — unexpected for a torch utility.", True),
            ("android.permission.ACCESS_FINE_LOCATION", "Location", "dangerous", "Requests precise GPS — unexpected for a torch utility.", True),
            ("android.permission.READ_PHONE_STATE", "Identifiers", "dangerous", "Reads device telephony state and identifiers.", True),
            ("android.permission.QUERY_ALL_PACKAGES", "Inventory", "signature", "Lists other installed apps on the device.", True),
            ("com.google.android.gms.permission.AD_ID", "Identifiers", "normal", "Reads the advertising ID for cross-app profiling.", True),
        ],
        "sdks": [
            ("Unity Ads Mediation (Demo)", "Advertising", "Unity", "Illustrative ad mediation SDK."),
            ("Adjust Attribution (Demo)", "Attribution", "Adjust", "Illustrative install-attribution SDK."),
            ("Crashlytics (Demo)", "Diagnostics", "Google", "Illustrative crash reporting SDK."),
        ],
        "versions": [
            ("1.0.0", 100, "Basic torch release (DEMO)", 2, 22.0),
            ("1.2.8", 128, "Added ad mediation and broad permissions (DEMO)", 7, 81.0),
        ],
    },
]


def seed_database(db: Session) -> dict[str, int]:
    """Insert default preference row and idempotent DEMO sample applications."""
    created_apps = 0

    default_pref = db.scalar(
        select(UserPreference).where(UserPreference.preference_key == "default")
    )
    if not default_pref:
        db.add(
            UserPreference(
                preference_key="default",
                theme_mode="system",
                demo_mode_enabled=True,
                notifications_enabled=True,
            )
        )

    now = datetime.now(timezone.utc)

    for item in DEMO_APPS:
        existing = db.scalar(
            select(Application).where(Application.package_name == item["package_name"])
        )
        if existing:
            continue

        app_record = Application(
            package_name=item["package_name"],
            name=item["name"],
            developer_name=item["developer_name"],
            category=item["category"],
            description=item["description"],
            play_store_url=item["play_store_url"],
            icon_accent=item["icon_accent"],
            latest_version_name=item["version_name"],
            latest_version_code=item["version_code"],
            is_demo=True,
            data_origin="DEMO",
        )
        db.add(app_record)
        db.flush()

        analyzed_at = now - timedelta(days=item["days_ago"])

        job = AnalysisJob(
            application_id=app_record.id,
            status="demo_completed",
            status_message="Illustrative DEMO report (not generated from a real APK).",
            engine_version="demo-fixture-v1",
            is_demo=True,
            started_at=analyzed_at,
            completed_at=analyzed_at,
        )
        db.add(job)
        db.flush()

        permissions = item["permissions"]
        sdks = item["sdks"]
        sensitive_count = sum(1 for p in permissions if p[4])
        perm_names = [p[0] for p in permissions]
        intel = evaluate_privacy_intelligence(
            declared_permissions=perm_names,
            manifest_present=True,
            app_category=item["category"],
            app_description=item["description"],
            has_certificate_metadata=True,
            has_version_metadata=True,
        )
        intel_dict = intel.to_dict()
        intel_dict["explanations"] = build_dual_mode_explanations(intel, app_label=item["name"])
        enriched_map = {e.permission_name: e for e in intel.enriched_permissions}

        result = AnalysisResult(
            analysis_job_id=job.id,
            package_name=item["package_name"],
            app_label=item["name"],
            version_name=item["version_name"],
            version_code=item["version_code"],
            min_sdk=item["min_sdk"],
            target_sdk=item["target_sdk"],
            manifest_present=True,
            summary=item["summary"],
            disclaimer=DEMO_DISCLAIMER,
            total_permissions=len(permissions),
            sensitive_permissions=sensitive_count,
            detected_sdks_count=len(sdks),
            intelligence_json=json.dumps(intel_dict),
            is_demo=True,
        )
        db.add(result)
        db.flush()

        for perm_name, category, level, explanation, is_sensitive in permissions:
            enriched = enriched_map.get(perm_name)
            db.add(
                DeclaredPermission(
                    analysis_result_id=result.id,
                    permission_name=perm_name,
                    category=category,
                    protection_level=level,
                    plain_explanation=explanation,
                    is_sensitive=is_sensitive,
                    sensitivity_tier=enriched.knowledge.sensitivity_tier if enriched else "unknown",
                    purpose_match_status=enriched.purpose_match.status if enriched else "insufficient_context",
                    purpose_reasoning=enriched.purpose_match.reasoning if enriched else None,
                    purpose_confidence=enriched.purpose_match.confidence if enriched else "low",
                )
            )

        db.add(
            RiskAssessment(
                analysis_result_id=result.id,
                score=intel.score,
                risk_level=intel.status,
                methodology_version=intel.methodology_version,
                rationale=intel.scoring_note,
                confidence_score=intel.confidence_score,
                confidence_level=intel.confidence_level,
                evidence_coverage_pct=intel.evidence_coverage_pct,
                breakdown_json=json.dumps([b.to_dict() for b in intel.breakdown]),
                relationships_json=json.dumps([r.to_dict() for r in intel.relationships]),
                missing_evidence_json=json.dumps(intel.missing_evidence),
                is_demo=True,
            )
        )

        for sdk_name, sdk_category, vendor, privacy_note in sdks:
            db.add(
                SDKDetection(
                    analysis_result_id=result.id,
                    sdk_name=sdk_name,
                    sdk_category=sdk_category,
                    vendor=vendor,
                    privacy_note=privacy_note,
                    confidence="demo",
                )
            )

        for ver_name, ver_code, note, perm_count, risk_score in item["versions"]:
            db.add(
                VersionHistory(
                    application_id=app_record.id,
                    version_name=ver_name,
                    version_code=ver_code,
                    released_note=note,
                    permissions_count=perm_count,
                    risk_score=risk_score,
                    is_demo=True,
                )
            )

        db.add(
            Report(
                analysis_job_id=job.id,
                title=f"{item['name']} — Sample Privacy Report (DEMO)",
                format="web",
                is_demo=True,
            )
        )
        created_apps += 1

    demo_references = [
        (
            "com.demo.simplecalculator",
            "Simple Calculator (DEMO)",
            "PrivacyLens Illustrative Labs",
            "a" * 64,
            "Illustrative DEMO reference fingerprint only — NOT a real publisher key.",
        ),
        (
            "com.demo.photoeditor",
            "Photo Editor (DEMO)",
            "PrivacyLens Illustrative Labs",
            "b" * 64,
            "Illustrative DEMO reference fingerprint only — NOT a real publisher key.",
        ),
        (
            "com.demo.navigationapp",
            "Navigation Application (DEMO)",
            "PrivacyLens Illustrative Labs",
            "c" * 64,
            "Illustrative DEMO reference fingerprint only — NOT a real publisher key.",
        ),
    ]
    created_refs = 0
    for pkg, name, dev, cert_fp, note in demo_references:
        exists_ref = db.scalar(
            select(IdentityReference).where(IdentityReference.package_name == pkg)
        )
        if not exists_ref:
            db.add(
                IdentityReference(
                    package_name=pkg,
                    display_name=name,
                    developer_name=dev,
                    expected_cert_sha256=cert_fp,
                    distribution_source="DEMO",
                    verification_status="demo",
                    notes=note,
                    is_demo=True,
                )
            )
            created_refs += 1

    db.commit()
    return {"created_demo_apps": created_apps, "created_demo_references": created_refs}


def main() -> None:
    configure_logging()
    with SessionLocal() as db:
        summary = seed_database(db)
        logger.info("Seed completed: %s", summary)


if __name__ == "__main__":
    main()
