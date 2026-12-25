"""Idempotent seed script inserting clearly labeled DEMO records for Phase 1."""

from datetime import datetime, timedelta, timezone
import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.logging import configure_logging
from app.database.session import SessionLocal
from app.models import (
    AnalysisJob,
    AnalysisResult,
    Application,
    DeclaredPermission,
    Report,
    RiskAssessment,
    SDKDetection,
    UserPreference,
    VersionHistory,
)

logger = logging.getLogger("privacylens.seed")

DEMO_DISCLAIMER = (
    "DEMONSTRATION DATA ONLY — This record is an illustrative Phase 1 sample generated "
    "to showcase the PrivacyLens report format. It is NOT derived from real APK parsing. "
    "A permissions list alone never proves an application is malicious."
)

DEMO_APPS = [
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
            status_message="Illustrative Phase 1 DEMO report (not generated from a real APK).",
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

        result = AnalysisResult(
            analysis_job_id=job.id,
            version_name=item["version_name"],
            version_code=item["version_code"],
            min_sdk=item["min_sdk"],
            target_sdk=item["target_sdk"],
            summary=item["summary"],
            disclaimer=DEMO_DISCLAIMER,
            total_permissions=len(permissions),
            sensitive_permissions=sensitive_count,
            detected_sdks_count=len(sdks),
            is_demo=True,
        )
        db.add(result)
        db.flush()

        for perm_name, category, level, explanation, is_sensitive in permissions:
            db.add(
                DeclaredPermission(
                    analysis_result_id=result.id,
                    permission_name=perm_name,
                    category=category,
                    protection_level=level,
                    plain_explanation=explanation,
                    is_sensitive=is_sensitive,
                )
            )

        db.add(
            RiskAssessment(
                analysis_result_id=result.id,
                score=item["risk_score"],
                risk_level=item["risk_level"],
                methodology_version="demo-v0",
                rationale=item["rationale"],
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

    db.commit()
    return {"created_demo_apps": created_apps}


def main() -> None:
    configure_logging()
    with SessionLocal() as db:
        summary = seed_database(db)
        logger.info("Seed completed: %s", summary)


if __name__ == "__main__":
    main()
