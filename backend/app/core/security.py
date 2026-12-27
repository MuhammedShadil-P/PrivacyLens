"""Security utilities for safe handling of untrusted APK uploads and URLs."""

import hashlib
import os
import re
import stat
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Optional
from urllib.parse import parse_qs, urlparse

# Valid ZIP/APK magic byte signatures
ZIP_MAGIC_SIGNATURES = (
    b"PK\x03\x04",  # Local file header
    b"PK\x05\x06",  # Empty archive end of central directory
    b"PK\x07\x08",  # Spanned archive signature
)

ALLOWED_EXTENSIONS = (".apk",)

# Static ZIP safety guardrails (Phase 1 metadata-only; never extracts or executes)
MAX_ZIP_ENTRIES = 50_000
MAX_ZIP_UNCOMPRESSED_BYTES = 2 * 1024 * 1024 * 1024  # 2 GiB cap
MAX_ZIP_COMPRESSION_RATIO = 100.0
MIN_BYTES_FOR_RATIO_CHECK = 10 * 1024 * 1024  # 10 MiB

_SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]+")
_PACKAGE_NAME_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9_]*(\.[a-zA-Z0-9_]+)+$")
_WINDOWS_DRIVE_RE = re.compile(r"^[A-Za-z]:")


@dataclass(frozen=True)
class ZipMetadataSummary:
    """Safe, metadata-only summary of an uploaded ZIP/APK central directory."""

    entry_count: int
    total_compressed_bytes: int
    total_uncompressed_bytes: int
    has_encrypted_entries: bool


class FileValidationError(ValueError):
    """Raised when an uploaded file fails security or format validation."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def sanitize_filename(raw_filename: Optional[str]) -> str:
    """Strip directory traversal components and unsafe characters from a filename."""
    if not raw_filename:
        raise FileValidationError("Missing filename. Please upload a valid .apk file.")

    # Reject null bytes explicitly
    if "\x00" in raw_filename:
        raise FileValidationError("Invalid filename characters detected.")

    # Normalize Windows and POSIX path separators before taking basename
    normalized = raw_filename.replace("\\", "/")
    base_name = os.path.basename(normalized).strip()

    if not base_name or base_name in (".", ".."):
        raise FileValidationError("Invalid filename. Please upload a valid .apk file.")

    cleaned = _SAFE_FILENAME_RE.sub("_", base_name).strip("._")
    if not cleaned:
        raise FileValidationError("Invalid filename after sanitization.")

    # Ensure length stays reasonable for storage/DB
    if len(cleaned) > 180:
        stem, ext = os.path.splitext(cleaned)
        cleaned = f"{stem[:170]}{ext}"

    return cleaned


def validate_apk_extension(filename: str) -> None:
    """Verify the uploaded filename ends with an allowed .apk extension."""
    lower = filename.lower()
    if not any(lower.endswith(ext) for ext in ALLOWED_EXTENSIONS):
        raise FileValidationError(
            "Unsupported file type. Only Android .apk files are accepted.",
            status_code=400,
        )


def validate_zip_magic_bytes(header: bytes) -> bool:
    """Verify the first bytes match a ZIP archive signature (APKs are ZIP files)."""
    return any(header.startswith(sig) for sig in ZIP_MAGIC_SIGNATURES)


def _is_symlink_member(info: zipfile.ZipInfo) -> bool:
    """Detect POSIX symlink entries inside a ZIP archive (defense-in-depth)."""
    unix_mode = (info.external_attr >> 16) & 0o170000
    return unix_mode == stat.S_IFLNK


def _has_unsafe_archive_member_path(member_name: str) -> bool:
    """Detect archive traversal paths (Zip Slip) without touching the filesystem."""
    if "\x00" in member_name or "\\" in member_name:
        return True
    if member_name.startswith("/") or _WINDOWS_DRIVE_RE.match(member_name):
        return True
    parts = member_name.split("/")
    return any(part == ".." for part in parts)


def inspect_zip_archive_safety(
    archive_path: Path,
    max_entries: int = MAX_ZIP_ENTRIES,
    max_uncompressed_bytes: int = MAX_ZIP_UNCOMPRESSED_BYTES,
    max_compression_ratio: float = MAX_ZIP_COMPRESSION_RATIO,
    min_bytes_for_ratio_check: int = MIN_BYTES_FOR_RATIO_CHECK,
) -> ZipMetadataSummary:
    """Inspect ZIP central directory metadata safely (never extracts or executes).

    Note: Passing ZIP structure checks does NOT prove a file is a valid or safe
    Android APK. Full manifest and signature verification occurs in Phase 2.
    """
    try:
        with zipfile.ZipFile(archive_path, mode="r") as zf:
            infos = zf.infolist()
    except (zipfile.BadZipFile, zipfile.LargeZipFile, EOFError, OSError) as exc:
        raise FileValidationError(
            "Malformed or unreadable APK/ZIP archive structure.",
            status_code=400,
        ) from exc

    if not infos:
        raise FileValidationError(
            "Uploaded archive contains no entries and cannot be a valid APK.",
            status_code=400,
        )

    if len(infos) > max_entries:
        raise FileValidationError(
            f"Archive exceeds maximum allowed entry count ({max_entries}).",
            status_code=400,
        )

    total_compressed = 0
    total_uncompressed = 0
    has_encrypted = False

    for info in infos:
        if _has_unsafe_archive_member_path(info.filename):
            raise FileValidationError(
                "Archive rejected: unsafe member path detected (possible path traversal).",
                status_code=400,
            )
        if _is_symlink_member(info):
            raise FileValidationError(
                "Archive rejected: symbolic link entry detected inside ZIP archive.",
                status_code=400,
            )
        if info.flag_bits & 0x1:
            has_encrypted = True
        total_compressed += max(0, info.compress_size)
        total_uncompressed += max(0, info.file_size)

        if total_uncompressed > max_uncompressed_bytes:
            raise FileValidationError(
                "Archive rejected: declared uncompressed size exceeds safety limit.",
                status_code=400,
            )

    if total_uncompressed >= min_bytes_for_ratio_check:
        effective_compressed = max(total_compressed, 1)
        if (total_uncompressed / effective_compressed) > max_compression_ratio:
            raise FileValidationError(
                "Archive rejected: extreme compression ratio detected (possible ZIP bomb).",
                status_code=400,
            )

    return ZipMetadataSummary(
        entry_count=len(infos),
        total_compressed_bytes=total_compressed,
        total_uncompressed_bytes=total_uncompressed,
        has_encrypted_entries=has_encrypted,
    )


def resolve_safe_storage_path(base_dir: Path, stored_filename: str) -> Path:
    """Resolve a target path and guarantee it cannot escape base_dir."""
    base_resolved = base_dir.resolve()
    base_resolved.mkdir(parents=True, exist_ok=True)
    target = (base_resolved / stored_filename).resolve()
    if base_resolved not in target.parents:
        raise FileValidationError("Unsafe storage path rejected.", status_code=400)
    return target


def extract_play_store_package_id(raw_url: str) -> Optional[str]:
    """Safely extract the Android package ID from a Google Play Store URL."""
    try:
        parsed = urlparse(raw_url.strip())
    except ValueError:
        return None

    if parsed.scheme not in ("http", "https"):
        return None
    if parsed.hostname not in ("play.google.com", "www.play.google.com"):
        return None
    if not parsed.path.startswith("/store/apps/details"):
        return None

    query = parse_qs(parsed.query)
    package_candidates = query.get("id")
    if not package_candidates:
        return None

    package_id = package_candidates[0].strip()
    if not _PACKAGE_NAME_RE.match(package_id) or len(package_id) > 150:
        return None
    return package_id


def is_valid_package_name(value: str) -> bool:
    """Return True if value resembles a valid Android applicationId/package name."""
    return bool(_PACKAGE_NAME_RE.match(value.strip())) and len(value.strip()) <= 150


def new_sha256_hasher() -> "hashlib._Hash":
    return hashlib.sha256()
