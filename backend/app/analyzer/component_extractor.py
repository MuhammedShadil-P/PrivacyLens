"""AndroidManifest.xml component extractor (activities, services, receivers, providers)."""

from typing import Optional
import xml.etree.ElementTree as ET

from app.analyzer.manifest_parser import ANDROID_NS, _parse_bool, _safe_str
from app.analyzer.models import ComponentEntry, ComponentType, ExportedStatus, IntentFilterEntry

COMPONENT_TAG_MAP: tuple[tuple[str, ComponentType], ...] = (
    ("activity", "activity"),
    ("activity-alias", "activity"),
    ("service", "service"),
    ("receiver", "receiver"),
    ("provider", "provider"),
)


def _normalize_component_name(raw_name: str, package_name: Optional[str]) -> str:
    """Preserve original name; resolve leading-dot shorthand cleanly only if package is known."""
    if raw_name.startswith(".") and package_name:
        return f"{package_name}{raw_name}"
    return raw_name


def _extract_intent_filters(element: ET.Element) -> list[IntentFilterEntry]:
    filters: list[IntentFilterEntry] = []
    for filt in element.findall("intent-filter")[:25]:
        actions = [
            name
            for node in filt.findall("action")
            if (name := _safe_str(node.attrib.get(f"{ANDROID_NS}name")))
        ]
        categories = [
            name
            for node in filt.findall("category")
            if (name := _safe_str(node.attrib.get(f"{ANDROID_NS}name")))
        ]
        schemes = [
            scheme
            for node in filt.findall("data")
            if (scheme := _safe_str(node.attrib.get(f"{ANDROID_NS}scheme")))
        ]
        if actions or categories or schemes:
            filters.append(
                IntentFilterEntry(
                    actions=actions,
                    categories=categories,
                    data_schemes=schemes,
                )
            )
    return filters


def _determine_exported_status(
    element: ET.Element,
    component_type: ComponentType,
    intent_filters: list[IntentFilterEntry],
    target_sdk: Optional[int],
) -> ExportedStatus:
    """Determine exported status strictly from manifest evidence; otherwise return 'unknown'."""
    explicit = _parse_bool(element.attrib.get(f"{ANDROID_NS}exported"))
    if explicit is True:
        return "true"
    if explicit is False:
        return "false"

    # Pre-API 31 implicit export rules only when targetSdkVersion is known
    if target_sdk is not None:
        if component_type in ("activity", "service", "receiver"):
            if intent_filters and target_sdk < 31:
                return "true"
            if not intent_filters:
                return "false"
        elif component_type == "provider" and target_sdk <= 16:
            return "true"
        elif component_type == "provider":
            return "false"

    return "unknown"


def extract_components(
    manifest_root: Optional[ET.Element],
    package_name: Optional[str],
    target_sdk: Optional[int],
) -> list[ComponentEntry]:
    """Extract declared activities, services, broadcast receivers, and content providers."""
    if manifest_root is None:
        return []

    application = manifest_root.find("application")
    if application is None:
        return []

    components: list[ComponentEntry] = []
    for tag, comp_type in COMPONENT_TAG_MAP:
        for node in application.findall(tag):
            raw_name = _safe_str(node.attrib.get(f"{ANDROID_NS}name"))
            if not raw_name:
                continue
            intent_filters = _extract_intent_filters(node)
            exported = _determine_exported_status(node, comp_type, intent_filters, target_sdk)
            permission = _safe_str(node.attrib.get(f"{ANDROID_NS}permission"))
            components.append(
                ComponentEntry(
                    component_type=comp_type,
                    name=_normalize_component_name(raw_name, package_name),
                    exported_status=exported,
                    permission=permission,
                    intent_filters=intent_filters,
                    source="AndroidManifest.xml",
                )
            )
    return components
