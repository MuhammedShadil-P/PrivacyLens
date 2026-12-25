"""Binary and plain AndroidManifest.xml parser backed by Androguard."""

from typing import Optional
import xml.etree.ElementTree as ET
import zipfile

from app.analyzer.models import ManifestResult
from app.analyzer.validator import MAX_MANIFEST_UNCOMPRESSED_BYTES

ANDROID_NS = "{http://schemas.android.com/apk/res/android}"


def _parse_int(value: Optional[str]) -> Optional[int]:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    try:
        return int(text, 0)
    except ValueError:
        return None


def _parse_bool(value: Optional[str]) -> Optional[bool]:
    if value is None:
        return None
    lower = str(value).strip().lower()
    if lower == "true":
        return True
    if lower == "false":
        return False
    return None


def _safe_str(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    cleaned = str(value).strip()
    return cleaned if cleaned else None


def parse_manifest_xml(
    apk_path_str: str,
    androguard_apk=None,
) -> tuple[ManifestResult, Optional[ET.Element]]:
    """Extract and parse AndroidManifest.xml safely, returning both summary and XML root.

    Supports Android binary XML (AXML) via Androguard as well as plain UTF-8 XML
    found in minimal synthetic test fixtures.
    """
    raw_manifest: Optional[bytes] = None

    try:
        with zipfile.ZipFile(apk_path_str, mode="r") as zf:
            if "AndroidManifest.xml" not in zf.namelist():
                return (
                    ManifestResult(
                        status="missing",
                        error_message="AndroidManifest.xml is missing from this archive.",
                    ),
                    None,
                )
            info = zf.getinfo("AndroidManifest.xml")
            if info.file_size > MAX_MANIFEST_UNCOMPRESSED_BYTES:
                return (
                    ManifestResult(
                        status="malformed",
                        error_message="AndroidManifest.xml exceeds the 10 MiB parsing limit.",
                    ),
                    None,
                )
            raw_manifest = zf.read(info)
    except (zipfile.BadZipFile, KeyError, RuntimeError, OSError):
        return (
            ManifestResult(
                status="error",
                error_message="Could not read AndroidManifest.xml from archive.",
            ),
            None,
        )

    if not raw_manifest:
        return (
            ManifestResult(
                status="malformed",
                error_message="AndroidManifest.xml is empty (0 bytes).",
            ),
            None,
        )

    root: Optional[ET.Element] = None
    xml_bytes = raw_manifest

    # Prefer Androguard's parsed manifest XML for real binary AXML files
    if androguard_apk is not None:
        try:
            ag_xml = androguard_apk.get_android_manifest_xml()
            if ag_xml is not None:
                from lxml import etree as lxml_etree

                serialized = lxml_etree.tostring(ag_xml, encoding="utf-8")
                root = ET.fromstring(serialized)
                xml_bytes = serialized
        except Exception:
            root = None

    # Fallback: try AXMLPrinter directly on raw bytes
    if root is None:
        try:
            from androguard.core.axml import AXMLPrinter

            axml = AXMLPrinter(raw_manifest)
            xml_obj = axml.get_xml_obj()
            if xml_obj is not None:
                from lxml import etree as lxml_etree

                serialized = lxml_etree.tostring(xml_obj, encoding="utf-8")
                root = ET.fromstring(serialized)
                xml_bytes = serialized
        except Exception:
            root = None

    # Fallback: plain UTF-8 XML (useful for synthetic test APKs)
    if root is None:
        stripped = raw_manifest.lstrip()
        if stripped.startswith(b"<?xml") or stripped.startswith(b"<manifest"):
            try:
                root = ET.fromstring(raw_manifest)
            except ET.ParseError:
                root = None

    if root is None or root.tag != "manifest":
        return (
            ManifestResult(
                status="malformed",
                xml_byte_size=len(raw_manifest),
                error_message=(
                    "AndroidManifest.xml could not be parsed as valid Android binary XML or XML."
                ),
            ),
            None,
        )

    uses_sdk = root.find("uses-sdk")
    application = root.find("application")

    app_metadata: list[dict[str, str]] = []
    if application is not None:
        for meta in application.findall("meta-data")[:100]:
            name = _safe_str(meta.attrib.get(f"{ANDROID_NS}name"))
            value = (
                _safe_str(meta.attrib.get(f"{ANDROID_NS}value"))
                or _safe_str(meta.attrib.get(f"{ANDROID_NS}resource"))
            )
            if name:
                app_metadata.append({"name": name, "value": value or "(unavailable)"})

    package_name = _safe_str(root.attrib.get("package"))
    version_name = _safe_str(root.attrib.get(f"{ANDROID_NS}versionName"))
    version_code = _parse_int(root.attrib.get(f"{ANDROID_NS}versionCode"))
    compile_sdk = _parse_int(root.attrib.get(f"{ANDROID_NS}compileSdkVersion"))
    platform_build = _safe_str(root.attrib.get("platformBuildVersionName")) or _safe_str(
        root.attrib.get("platformBuildVersionCode")
    )

    min_sdk = _parse_int(uses_sdk.attrib.get(f"{ANDROID_NS}minSdkVersion")) if uses_sdk is not None else None
    target_sdk = _parse_int(uses_sdk.attrib.get(f"{ANDROID_NS}targetSdkVersion")) if uses_sdk is not None else None
    max_sdk = _parse_int(uses_sdk.attrib.get(f"{ANDROID_NS}maxSdkVersion")) if uses_sdk is not None else None

    raw_label = _safe_str(application.attrib.get(f"{ANDROID_NS}label")) if application is not None else None
    debuggable = _parse_bool(application.attrib.get(f"{ANDROID_NS}debuggable")) if application is not None else None
    allow_backup = _parse_bool(application.attrib.get(f"{ANDROID_NS}allowBackup")) if application is not None else None
    cleartext = (
        _parse_bool(application.attrib.get(f"{ANDROID_NS}usesCleartextTraffic"))
        if application is not None
        else None
    )

    # Enrich with Androguard helpers only when missing from raw XML attributes
    if androguard_apk is not None:
        try:
            if not package_name:
                package_name = _safe_str(androguard_apk.get_package())
            if not version_name:
                version_name = _safe_str(androguard_apk.get_androidversion_name())
            if version_code is None:
                version_code = _parse_int(androguard_apk.get_androidversion_code())
            if min_sdk is None:
                min_sdk = _parse_int(androguard_apk.get_min_sdk_version())
            if target_sdk is None:
                target_sdk = _parse_int(androguard_apk.get_target_sdk_version())
            if max_sdk is None:
                max_sdk = _parse_int(androguard_apk.get_max_sdk_version())
            ag_label = _safe_str(androguard_apk.get_app_name())
            if ag_label and (not raw_label or raw_label.startswith("@")):
                raw_label = ag_label
        except Exception:
            pass

    return (
        ManifestResult(
            status="extracted",
            package_name=package_name,
            version_name=version_name,
            version_code=version_code,
            min_sdk=min_sdk,
            target_sdk=target_sdk,
            max_sdk=max_sdk,
            compile_sdk=compile_sdk,
            platform_build_version=platform_build,
            app_label_raw=raw_label,
            debuggable=debuggable,
            allow_backup=allow_backup,
            uses_cleartext_traffic=cleartext,
            application_metadata=app_metadata,
            xml_byte_size=len(xml_bytes),
        ),
        root,
    )
