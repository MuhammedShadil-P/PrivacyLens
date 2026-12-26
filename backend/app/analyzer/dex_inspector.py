"""Safe, bounded static DEX bytecode inspector (Phase 4).

Security rules:
- Never executes, loads, or imports code from an uploaded DEX/APK archive.
- Reads only `classes*.dex` entries inside bounded size/count limits.
- Reports code references strictly as STATIC EVIDENCE — never proof of runtime execution.
"""

from dataclasses import dataclass, field
import re
from pathlib import Path
from typing import Any
import zipfile

from app.analyzer.models import CodeEvidenceEntry, DexFileSummary, DexInspectionResult

MAX_DEX_FILES = 8
MAX_DEX_BYTES = 16 * 1024 * 1024  # 16 MiB per DEX file
MAX_CLASS_SAMPLES = 4000
MAX_EVIDENCE_ITEMS = 80
MAX_PREFIXES = 400

DEX_ENTRY_RE = re.compile(r"^classes\d*\.dex$")
DEX_MAGIC_RE = re.compile(rb"^dex\n0\d\d\x00$")

# Static API/pattern rules mapping Android classes/methods to neutral capability categories.
# Presence indicates a static code reference only — NOT proof of runtime invocation.
API_EVIDENCE_RULES: tuple[tuple[str, str, str, str, str], ...] = (
    (
        "Location APIs",
        "android/location/LocationManager",
        "api_reference",
        "medium",
        "Static reference to Android LocationManager (GPS/network location API).",
    ),
    (
        "Location APIs",
        "com/google/android/gms/location/FusedLocationProviderClient",
        "api_reference",
        "medium",
        "Static reference to Google Play Services Fused Location API.",
    ),
    (
        "Camera APIs",
        "android/hardware/camera2/",
        "api_reference",
        "medium",
        "Static reference to Android Camera2 hardware API.",
    ),
    (
        "Camera APIs",
        "android/hardware/Camera",
        "api_reference",
        "medium",
        "Static reference to legacy Android Camera API.",
    ),
    (
        "Microphone APIs",
        "android/media/AudioRecord",
        "api_reference",
        "medium",
        "Static reference to AudioRecord microphone capture class.",
    ),
    (
        "Microphone APIs",
        "android/media/MediaRecorder",
        "api_reference",
        "medium",
        "Static reference to MediaRecorder (audio/video capture).",
    ),
    (
        "Contacts & Calendar",
        "android/provider/ContactsContract",
        "api_reference",
        "medium",
        "Static reference to Android ContactsContract provider.",
    ),
    (
        "SMS & Telephony",
        "android/telephony/SmsManager",
        "api_reference",
        "high",
        "Static reference to SmsManager (sending/managing SMS).",
    ),
    (
        "SMS & Telephony",
        "android/telephony/TelephonyManager",
        "api_reference",
        "medium",
        "Static reference to TelephonyManager (carrier/device state APIs).",
    ),
    (
        "Device Identifiers",
        "getDeviceId",
        "identifier_call",
        "medium",
        "Static string/method reference to getDeviceId (restricted on Android 10+).",
    ),
    (
        "Device Identifiers",
        "getAndroidId",
        "identifier_call",
        "low",
        "Static reference to Android ID helper or identifier lookup.",
    ),
    (
        "Clipboard Access",
        "android/content/ClipboardManager",
        "api_reference",
        "medium",
        "Static reference to ClipboardManager (reading/writing clipboard).",
    ),
    (
        "WebView JS Bridge",
        "addJavascriptInterface",
        "webview_bridge",
        "high",
        "Static reference to WebView.addJavascriptInterface (review exposed methods).",
    ),
    (
        "Dynamic Code Loading",
        "dalvik/system/DexClassLoader",
        "dynamic_loading",
        "high",
        "Static reference to DexClassLoader (can load external code at runtime).",
    ),
    (
        "Dynamic Code Loading",
        "dalvik/system/PathClassLoader",
        "dynamic_loading",
        "low",
        "Static reference to PathClassLoader.",
    ),
    (
        "Network & HTTP",
        "java/net/HttpURLConnection",
        "network_api",
        "low",
        "Static reference to standard Java HttpURLConnection.",
    ),
    (
        "Network & HTTP",
        "okhttp3/OkHttpClient",
        "network_api",
        "low",
        "Static reference to OkHttpClient networking library.",
    ),
    (
        "Package Inventory",
        "getInstalledPackages",
        "inventory_api",
        "medium",
        "Static reference to getInstalledPackages (queries installed apps).",
    ),
    (
        "Reflection",
        "java/lang/reflect/Method",
        "reflection_api",
        "low",
        "Static reference to Java reflection APIs (common in frameworks; can obscure calls).",
    ),
)

PACKAGE_DESC_RE = re.compile(rb"L([a-zA-Z0-9_]+(?:/[a-zA-Z0-9_$]+){1,6});")


def _extract_package_prefix(descriptor: str) -> str | None:
    clean = descriptor.strip().lstrip("L").rstrip(";").replace("/", ".")
    parts = clean.split(".")
    if len(parts) < 2:
        return None
    # Preserve package segments excluding the final class name (up to 5 segments)
    # so sibling SDKs like com.google.firebase.analytics vs .crashlytics stay distinct.
    pkg_parts = parts[:-1]
    return ".".join(pkg_parts[:5]) if pkg_parts else None


def _scan_raw_dex_bytes(
    dex_name: str,
    raw_bytes: bytes,
    prefixes: set[str],
    seen_evidence: set[tuple[str, str]],
    evidence: list[CodeEvidenceEntry],
    class_samples: set[str],
) -> None:
    """Safe bounded fallback scanner over DEX bytes without loading/executing code."""
    for match in PACKAGE_DESC_RE.finditer(raw_bytes):
        if len(class_samples) >= MAX_CLASS_SAMPLES and len(prefixes) >= MAX_PREFIXES:
            break
        try:
            cls = match.group(1).decode("ascii", errors="ignore")
        except Exception:
            continue
        if not cls:
            continue
        if len(class_samples) < MAX_CLASS_SAMPLES:
            class_samples.add(cls.replace("/", "."))
        prefix = _extract_package_prefix(cls)
        if prefix and len(prefixes) < MAX_PREFIXES:
            prefixes.add(prefix)

    for category, pattern, ind_type, confidence, note in API_EVIDENCE_RULES:
        if len(evidence) >= MAX_EVIDENCE_ITEMS:
            break
        key = (category, pattern)
        if key in seen_evidence:
            continue
        if pattern.encode("utf-8") in raw_bytes:
            seen_evidence.add(key)
            evidence.append(
                CodeEvidenceEntry(
                    category=category,
                    api_signature=pattern,
                    indicator_type=ind_type,
                    matched_class=None,
                    dex_file=dex_name,
                    evidence_note=note,
                    confidence=confidence,
                    source="dex_string_scan",
                )
            )


def _scan_with_androguard_dex(
    dex_name: str,
    raw_bytes: bytes,
    prefixes: set[str],
    seen_evidence: set[tuple[str, str]],
    evidence: list[CodeEvidenceEntry],
    class_samples: set[str],
) -> tuple[int, bool]:
    """Parse DEX structure statically using Androguard DEX without executing bytecode."""
    from androguard.core.dex import DEX

    dvm = DEX(raw_bytes)
    classes = list(dvm.get_classes())
    class_count = len(classes)

    for cls in classes[:MAX_CLASS_SAMPLES]:
        cname = cls.get_name() or ""
        if cname:
            class_samples.add(cname.lstrip("L").rstrip(";").replace("/", "."))
            prefix = _extract_package_prefix(cname)
            if prefix and len(prefixes) < MAX_PREFIXES:
                prefixes.add(prefix)

    # Combine DEX string table & class names for fast static reference matching
    strings = set()
    try:
        for s in dvm.get_strings():
            if len(strings) >= 25000:
                break
            if isinstance(s, str):
                strings.add(s)
    except Exception:
        pass

    haystack = "\n".join(strings) + "\n" + "\n".join(s.replace(".", "/") for s in class_samples)

    for category, pattern, ind_type, confidence, note in API_EVIDENCE_RULES:
        if len(evidence) >= MAX_EVIDENCE_ITEMS:
            break
        key = (category, pattern)
        if key in seen_evidence:
            continue
        if pattern in haystack:
            seen_evidence.add(key)
            evidence.append(
                CodeEvidenceEntry(
                    category=category,
                    api_signature=pattern,
                    indicator_type=ind_type,
                    matched_class=None,
                    dex_file=dex_name,
                    evidence_note=note,
                    confidence=confidence,
                    source="androguard_dex",
                )
            )

    return class_count, True


def inspect_dex_files(apk_path: Path) -> DexInspectionResult:
    """Inspect classes*.dex entries inside an APK ZIP safely and statically."""
    notes: list[str] = [
        "Static DEX inspection identifies code references only — it does NOT prove runtime execution or data transmission."
    ]
    dex_files: list[DexFileSummary] = []
    evidence: list[CodeEvidenceEntry] = []
    seen_evidence: set[tuple[str, str]] = set()
    prefixes: set[str] = set()
    class_samples: set[str] = set()

    if not apk_path.exists():
        return DexInspectionResult(
            status="unavailable",
            notes=notes + ["APK file path unavailable for DEX inspection."],
        )

    try:
        with zipfile.ZipFile(apk_path, "r") as zf:
            dex_infos = sorted(
                (info for info in zf.infolist() if DEX_ENTRY_RE.match(info.filename)),
                key=lambda i: i.filename,
            )
            if not dex_infos:
                return DexInspectionResult(
                    status="unavailable",
                    dex_count=0,
                    notes=notes + ["No classes*.dex entries found inside this archive."],
                )

            if len(dex_infos) > MAX_DEX_FILES:
                notes.append(
                    f"Archive contains {len(dex_infos)} DEX files; scanned the first {MAX_DEX_FILES} within resource limits."
                )

            any_parsed = False
            any_malformed = False
            total_bytes = 0
            total_classes = 0

            for info in dex_infos[:MAX_DEX_FILES]:
                if info.file_size > MAX_DEX_BYTES:
                    any_malformed = True
                    dex_files.append(
                        DexFileSummary(
                            filename=info.filename,
                            size_bytes=info.file_size,
                            parser_mode="skipped_oversize",
                            status="unsupported",
                            note=f"Skipped because DEX exceeds {MAX_DEX_BYTES // (1024 * 1024)} MiB per-file limit.",
                        )
                    )
                    continue

                raw = zf.read(info.filename)
                total_bytes += len(raw)
                header_ok = bool(DEX_MAGIC_RE.match(raw[:8]))

                if not header_ok:
                    any_malformed = True
                    dex_files.append(
                        DexFileSummary(
                            filename=info.filename,
                            size_bytes=len(raw),
                            parser_mode="invalid_header",
                            status="malformed",
                            note="DEX magic header does not match Android Dalvik format (dex\\n0XX\\0).",
                        )
                    )
                    continue

                parsed_ok = False
                class_count = 0
                try:
                    class_count, parsed_ok = _scan_with_androguard_dex(
                        dex_name=info.filename,
                        raw_bytes=raw,
                        prefixes=prefixes,
                        seen_evidence=seen_evidence,
                        evidence=evidence,
                        class_samples=class_samples,
                    )
                except Exception:
                    parsed_ok = False

                if parsed_ok:
                    any_parsed = True
                    total_classes += class_count
                    dex_files.append(
                        DexFileSummary(
                            filename=info.filename,
                            size_bytes=len(raw),
                            class_count=class_count,
                            parser_mode="androguard_dex",
                            status="extracted",
                        )
                    )
                else:
                    # Honest fallback for minimal/non-standard DEX fixtures
                    _scan_raw_dex_bytes(
                        dex_name=info.filename,
                        raw_bytes=raw,
                        prefixes=prefixes,
                        seen_evidence=seen_evidence,
                        evidence=evidence,
                        class_samples=class_samples,
                    )
                    any_parsed = True
                    any_malformed = True
                    dex_files.append(
                        DexFileSummary(
                            filename=info.filename,
                            size_bytes=len(raw),
                            class_count=None,
                            parser_mode="string_scan_fallback",
                            status="partial",
                            note="Full Dalvik parsing failed; used bounded static descriptor/string scan.",
                        )
                    )

            if any_parsed and not any_malformed:
                status = "complete"
            elif any_parsed:
                status = "partial"
            else:
                status = "failed"

            if status == "partial":
                notes.append(
                    "Some DEX files used fallback scanning or were skipped; treat references as partial coverage."
                )

            return DexInspectionResult(
                status=status,
                dex_count=len(dex_infos),
                total_dex_bytes=total_bytes,
                total_classes_seen=total_classes,
                dex_files=dex_files,
                package_prefixes=sorted(prefixes)[:MAX_PREFIXES],
                code_evidence=evidence,
                notes=notes,
            )
    except Exception:
        return DexInspectionResult(
            status="failed",
            notes=notes + ["Could not safely open archive for static DEX inspection."],
        )
