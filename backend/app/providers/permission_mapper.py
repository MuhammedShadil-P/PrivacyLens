"""Careful mapping of Google Play human-readable permission disclosures to Android names.

Google Play returns permission groups and prose descriptions (not exact manifest strings).
Every mapped entry retains the original Play text in `original_text`, and unmapped entries
are preserved verbatim with `is_mapped=False` and `extraction_status='unmapped_disclosure'`.
"""

from dataclasses import dataclass
import re


@dataclass(frozen=True)
class MappedPlayPermission:
    permission_name: str
    group: str
    original_text: str
    is_mapped: bool
    extraction_status: str  # "mapped_disclosure" | "unmapped_disclosure"


# Ordered carefully from more-specific phrases to broader phrases.
_DESCRIPTION_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"precise location|gps and network", re.I), "android.permission.ACCESS_FINE_LOCATION"),
    (re.compile(r"approximate location|network-based", re.I), "android.permission.ACCESS_COARSE_LOCATION"),
    (re.compile(r"background location", re.I), "android.permission.ACCESS_BACKGROUND_LOCATION"),
    (re.compile(r"take pictures and videos|camera", re.I), "android.permission.CAMERA"),
    (re.compile(r"record audio|microphone", re.I), "android.permission.RECORD_AUDIO"),
    (re.compile(r"read your contacts|find accounts on the device", re.I), "android.permission.READ_CONTACTS"),
    (re.compile(r"modify your contacts", re.I), "android.permission.WRITE_CONTACTS"),
    (re.compile(r"read call log", re.I), "android.permission.READ_CALL_LOG"),
    (re.compile(r"write call log", re.I), "android.permission.WRITE_CALL_LOG"),
    (re.compile(r"directly call phone numbers", re.I), "android.permission.CALL_PHONE"),
    (re.compile(r"read phone status and identity", re.I), "android.permission.READ_PHONE_STATE"),
    (re.compile(r"receive text messages \(sms\)|read your text messages \(sms", re.I), "android.permission.READ_SMS"),
    (re.compile(r"send sms messages", re.I), "android.permission.SEND_SMS"),
    (re.compile(r"read calendar events", re.I), "android.permission.READ_CALENDAR"),
    (re.compile(r"add or modify calendar events", re.I), "android.permission.WRITE_CALENDAR"),
    (re.compile(r"read the contents of your (usb|shared) storage", re.I), "android.permission.READ_EXTERNAL_STORAGE"),
    (re.compile(r"modify or delete the contents of your (usb|shared) storage", re.I), "android.permission.WRITE_EXTERNAL_STORAGE"),
    (re.compile(r"full network access", re.I), "android.permission.INTERNET"),
    (re.compile(r"view network connections", re.I), "android.permission.ACCESS_NETWORK_STATE"),
    (re.compile(r"view wi-?fi connections", re.I), "android.permission.ACCESS_WIFI_STATE"),
    (re.compile(r"change network connectivity", re.I), "android.permission.CHANGE_NETWORK_STATE"),
    (re.compile(r"pair with bluetooth devices|access bluetooth settings", re.I), "android.permission.BLUETOOTH"),
    (re.compile(r"control near field communication", re.I), "android.permission.NFC"),
    (re.compile(r"control vibration", re.I), "android.permission.VIBRATE"),
    (re.compile(r"prevent (phone|device) from sleeping", re.I), "android.permission.WAKE_LOCK"),
    (re.compile(r"run at startup", re.I), "android.permission.RECEIVE_BOOT_COMPLETED"),
    (re.compile(r"run foreground service", re.I), "android.permission.FOREGROUND_SERVICE"),
    (re.compile(r"draw over other apps", re.I), "android.permission.SYSTEM_ALERT_WINDOW"),
    (re.compile(r"post notifications|show notifications", re.I), "android.permission.POST_NOTIFICATIONS"),
    (re.compile(r"receive data from internet", re.I), "android.permission.INTERNET"),
    (re.compile(r"biometric|use fingerprint", re.I), "android.permission.USE_BIOMETRIC"),
    (re.compile(r"body sensors", re.I), "android.permission.BODY_SENSORS"),
    (re.compile(r"physical activity|activity recognition", re.I), "android.permission.ACTIVITY_RECOGNITION"),
    (re.compile(r"query all packages|view installed apps", re.I), "android.permission.QUERY_ALL_PACKAGES"),
    (re.compile(r"install shortcuts", re.I), "com.android.launcher.permission.INSTALL_SHORTCUT"),
]


def _slugify_label(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    return (slug[:64] or "unknown")


def map_play_permissions_dict(raw_permissions: dict[str, list[str]] | None) -> list[MappedPlayPermission]:
    """Convert google-play-scraper permissions() dict into honest MappedPlayPermission entries.

    Deduplicates mapped Android permission names while preserving unmapped descriptions verbatim.
    """
    if not raw_permissions or not isinstance(raw_permissions, dict):
        return []

    mapped: list[MappedPlayPermission] = []
    seen_keys: set[tuple[str, str]] = set()

    for group_name, descriptions in raw_permissions.items():
        if not isinstance(descriptions, list):
            continue
        clean_group = str(group_name or "Other").strip()[:64]
        for desc in descriptions:
            original = str(desc or "").strip()
            if not original:
                continue

            matched_android: str | None = None
            for pattern, android_perm in _DESCRIPTION_PATTERNS:
                if pattern.search(original):
                    matched_android = android_perm
                    break

            if matched_android:
                key = (matched_android, "mapped")
                if key in seen_keys:
                    continue
                seen_keys.add(key)
                mapped.append(
                    MappedPlayPermission(
                        permission_name=matched_android,
                        group=clean_group,
                        original_text=original,
                        is_mapped=True,
                        extraction_status="mapped_disclosure",
                    )
                )
            else:
                synthetic_label = f"play.disclosure.{_slugify_label(original)}"
                key = (synthetic_label, "unmapped")
                if key in seen_keys:
                    continue
                seen_keys.add(key)
                mapped.append(
                    MappedPlayPermission(
                        permission_name=synthetic_label,
                        group=clean_group,
                        original_text=original,
                        is_mapped=False,
                        extraction_status="unmapped_disclosure",
                    )
                )

    return mapped
