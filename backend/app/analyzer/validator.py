"""Safe pre-parse static validation for untrusted Android APK archives."""

from pathlib import Path
import zipfile

from app.analyzer.models import ValidationResult
from app.core.security import (
    MAX_ZIP_COMPRESSION_RATIO,
    MAX_ZIP_ENTRIES,
    MAX_ZIP_UNCOMPRESSED_BYTES,
    MIN_BYTES_FOR_RATIO_CHECK,
    _has_unsafe_archive_member_path,
    _is_symlink_member,
    validate_zip_magic_bytes,
)

MAX_MANIFEST_UNCOMPRESSED_BYTES = 10 * 1024 * 1024  # 10 MiB safety cap for AndroidManifest.xml


def validate_apk_archive(
    apk_path: Path,
    max_file_bytes: int,
    max_entries: int = MAX_ZIP_ENTRIES,
    max_uncompressed_bytes: int = MAX_ZIP_UNCOMPRESSED_BYTES,
    max_compression_ratio: float = MAX_ZIP_COMPRESSION_RATIO,
) -> ValidationResult:
    """Validate file existence, bounds, ZIP integrity, and manifest presence without extracting."""
    if not apk_path.exists() or apk_path.is_symlink() or not apk_path.is_file():
        return ValidationResult(
            valid=False,
            error_code="file_unavailable",
            error_message="Uploaded APK binary could not be accessed for static inspection.",
        )

    try:
        file_size = apk_path.stat().st_size
    except OSError:
        return ValidationResult(
            valid=False,
            error_code="file_stat_failed",
            error_message="Uploaded APK metadata could not be read.",
        )

    if file_size == 0:
        return ValidationResult(
            valid=False,
            error_code="empty_file",
            error_message="APK file is empty (0 bytes).",
        )

    if file_size > max_file_bytes:
        return ValidationResult(
            valid=False,
            error_code="file_too_large",
            error_message="APK file exceeds the configured analysis size limit.",
        )

    try:
        with open(apk_path, "rb") as handle:
            header = handle.read(8)
    except OSError:
        return ValidationResult(
            valid=False,
            error_code="file_read_failed",
            error_message="APK header could not be read.",
        )

    if not validate_zip_magic_bytes(header):
        return ValidationResult(
            valid=False,
            error_code="invalid_zip_header",
            error_message="File does not begin with a valid ZIP/APK signature.",
        )

    try:
        with zipfile.ZipFile(apk_path, mode="r") as zf:
            infos = zf.infolist()
    except (zipfile.BadZipFile, zipfile.LargeZipFile, EOFError, OSError):
        return ValidationResult(
            valid=False,
            error_code="corrupted_zip",
            error_message="Archive is malformed or corrupted and could not be opened safely.",
        )

    if not infos:
        return ValidationResult(
            valid=False,
            error_code="empty_archive",
            error_message="Archive contains zero entries.",
        )

    if len(infos) > max_entries:
        return ValidationResult(
            valid=False,
            error_code="too_many_entries",
            error_message=f"Archive exceeds maximum allowed entry count ({max_entries}).",
        )

    warnings: list[str] = []
    manifest_present = False
    manifest_size = 0
    has_encrypted = False
    dex_count = 0
    has_meta_inf = False
    total_compressed = 0
    total_uncompressed = 0

    for info in infos:
        if _has_unsafe_archive_member_path(info.filename):
            return ValidationResult(
                valid=False,
                error_code="unsafe_archive_path",
                error_message="Archive contains unsafe member paths (possible Zip Slip traversal).",
            )
        if _is_symlink_member(info):
            return ValidationResult(
                valid=False,
                error_code="unsafe_symlink_entry",
                error_message="Archive rejected: symbolic link entries are not permitted.",
            )
        if info.flag_bits & 0x1:
            has_encrypted = True

        if info.filename == "AndroidManifest.xml":
            manifest_present = True
            manifest_size = max(0, info.file_size)
        elif info.filename.endswith(".dex") and "/" not in info.filename:
            dex_count += 1
        elif info.filename.startswith("META-INF/"):
            has_meta_inf = True

        total_compressed += max(0, info.compress_size)
        total_uncompressed += max(0, info.file_size)

        if total_uncompressed > max_uncompressed_bytes:
            return ValidationResult(
                valid=False,
                error_code="archive_uncompressed_limit",
                error_message="Archive declared uncompressed size exceeds static analysis safety limit.",
            )

    if total_uncompressed >= MIN_BYTES_FOR_RATIO_CHECK:
        effective_compressed = max(total_compressed, 1)
        if (total_uncompressed / effective_compressed) > max_compression_ratio:
            return ValidationResult(
                valid=False,
                error_code="zip_bomb_detected",
                error_message="Archive rejected due to extreme compression ratio (possible ZIP bomb).",
            )

    if manifest_present and manifest_size > MAX_MANIFEST_UNCOMPRESSED_BYTES:
        return ValidationResult(
            valid=False,
            error_code="manifest_too_large",
            error_message="AndroidManifest.xml exceeds the 10 MiB safe parsing limit.",
        )

    if not manifest_present:
        warnings.append(
            "AndroidManifest.xml was not found at the archive root. "
            "Manifest metadata, permissions, and components cannot be extracted."
        )
    if has_encrypted:
        warnings.append("Archive declares encrypted ZIP entries; some data may be unreadable.")
    if dex_count == 0:
        warnings.append(
            "No root classes*.dex entries detected; static DEX and SDK inspection are unavailable."
        )

    return ValidationResult(
        valid=True,
        manifest_present=manifest_present,
        entry_count=len(infos),
        total_compressed_bytes=total_compressed,
        total_uncompressed_bytes=total_uncompressed,
        has_encrypted_entries=has_encrypted,
        has_dex_entries=dex_count > 0,
        dex_entry_count=dex_count,
        has_meta_inf=has_meta_inf,
        warnings=warnings,
    )
