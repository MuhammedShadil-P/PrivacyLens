"""Streaming SHA-256 fingerprinting and file size measurement."""

import hashlib
from pathlib import Path

from app.analyzer.models import FingerprintResult

HASH_CHUNK_BYTES = 1024 * 1024  # 1 MiB


def compute_apk_fingerprint(apk_path: Path) -> FingerprintResult:
    """Compute SHA-256 hash and exact byte size by streaming file contents."""
    hasher = hashlib.sha256()
    total_bytes = 0

    with open(apk_path, "rb") as handle:
        while True:
            chunk = handle.read(HASH_CHUNK_BYTES)
            if not chunk:
                break
            hasher.update(chunk)
            total_bytes += len(chunk)

    return FingerprintResult(
        file_size_bytes=total_bytes,
        sha256_hash=hasher.hexdigest(),
        source="raw_apk_bytes",
    )
