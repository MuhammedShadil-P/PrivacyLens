"""Declared permission extractor (Phase 2 — no purpose inference or risk scoring)."""

from collections import OrderedDict
from typing import Optional
import xml.etree.ElementTree as ET

from app.analyzer.manifest_parser import ANDROID_NS, _parse_int, _safe_str
from app.analyzer.models import PermissionEntry

PERMISSION_TAGS = ("uses-permission", "uses-permission-sdk-23")


def extract_declared_permissions(
    manifest_root: Optional[ET.Element],
    androguard_apk=None,
) -> list[PermissionEntry]:
    """Extract exact declared permission strings and deduplicate while tracking occurrences.

    Phase 2 deliberately does NOT attach risk scores, sensitivity claims, or purpose
    intelligence. Declared permissions do not necessarily execute at runtime.
    """
    dedup: OrderedDict[str, PermissionEntry] = OrderedDict()

    if manifest_root is not None:
        for tag in PERMISSION_TAGS:
            for elem in manifest_root.findall(tag):
                name = _safe_str(elem.attrib.get(f"{ANDROID_NS}name"))
                if not name:
                    continue
                max_sdk = _parse_int(elem.attrib.get(f"{ANDROID_NS}maxSdkVersion"))
                if name in dedup:
                    dedup[name].occurrence_count += 1
                    if dedup[name].max_sdk_version is None and max_sdk is not None:
                        dedup[name].max_sdk_version = max_sdk
                else:
                    dedup[name] = PermissionEntry(
                        permission_name=name,
                        source_element=tag,
                        occurrence_count=1,
                        max_sdk_version=max_sdk,
                        source="AndroidManifest.xml",
                        extraction_status="extracted",
                    )

    # Supplement only if XML element walk returned empty and Androguard found permissions
    if not dedup and androguard_apk is not None:
        try:
            for perm in androguard_apk.get_permissions() or []:
                clean = _safe_str(perm)
                if not clean:
                    continue
                if clean in dedup:
                    dedup[clean].occurrence_count += 1
                else:
                    dedup[clean] = PermissionEntry(
                        permission_name=clean,
                        source_element="uses-permission",
                        occurrence_count=1,
                        source="AndroidManifest.xml (androguard)",
                        extraction_status="extracted",
                    )
        except Exception:
            pass

    return list(dedup.values())
