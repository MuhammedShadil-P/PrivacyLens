"""Security and functional tests for /api/v1/uploads."""

import io
from pathlib import Path
import zipfile

from fastapi.testclient import TestClient
import pytest

from app.core.security import FileValidationError, inspect_zip_archive_safety


def _build_minimal_zip_apk(entries: dict[str, bytes] | None = None) -> bytes:
    buffer = io.BytesIO()
    payload = entries if entries is not None else {"META-INF/TEST.TXT": b"phase1-test-artifact"}
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, data in payload.items():
            zf.writestr(name, data)
    return buffer.getvalue()


def test_upload_valid_apk_succeeds_and_lists_record(client: TestClient) -> None:
    apk_bytes = _build_minimal_zip_apk()
    response = client.post(
        "/api/v1/uploads",
        files={"file": ("../../SampleApp.apk", apk_bytes, "application/vnd.android.package-archive")},
    )
    assert response.status_code == 201
    body = response.json()
    # Path traversal stripped from original filename
    assert body["original_filename"] == "SampleApp.apk"
    assert body["file_size_bytes"] == len(apk_bytes)
    assert len(body["sha256_hash"]) == 64
    assert body["analysis_status"] == "queued"
    assert "isolated static APK analysis" in body["analysis_note"]

    listing = client.get("/api/v1/uploads")
    assert listing.status_code == 200
    assert listing.json()["total"] == 1


def test_upload_rejects_wrong_extension(client: TestClient) -> None:
    response = client.post(
        "/api/v1/uploads",
        files={"file": ("notes.txt", b"hello world", "text/plain")},
    )
    assert response.status_code == 400
    assert "apk" in response.json()["detail"].lower()


def test_upload_rejects_empty_file(client: TestClient) -> None:
    response = client.post(
        "/api/v1/uploads",
        files={"file": ("empty.apk", b"", "application/vnd.android.package-archive")},
    )
    assert response.status_code == 400
    assert "empty" in response.json()["detail"].lower()


def test_upload_rejects_invalid_magic_bytes(client: TestClient) -> None:
    response = client.post(
        "/api/v1/uploads",
        files={"file": ("fake.apk", b"not-a-zip-file", "application/octet-stream")},
    )
    assert response.status_code == 400
    assert "header" in response.json()["detail"].lower()


def test_upload_rejects_spoofed_magic_bytes_corrupt_zip(client: TestClient) -> None:
    response = client.post(
        "/api/v1/uploads",
        files={"file": ("corrupt.apk", b"PK\x03\x04this-is-not-a-real-zip", "application/octet-stream")},
    )
    assert response.status_code == 400
    assert "malformed" in response.json()["detail"].lower()


def test_upload_rejects_empty_zip_archive(client: TestClient) -> None:
    empty_zip = _build_minimal_zip_apk(entries={})
    response = client.post(
        "/api/v1/uploads",
        files={"file": ("blank.apk", empty_zip, "application/vnd.android.package-archive")},
    )
    assert response.status_code == 400
    assert "no entries" in response.json()["detail"].lower()


def test_upload_rejects_archive_member_traversal(client: TestClient) -> None:
    traversal_zip = _build_minimal_zip_apk(entries={"../evil.sh": b"echo bad"})
    response = client.post(
        "/api/v1/uploads",
        files={"file": ("zipslip.apk", traversal_zip, "application/vnd.android.package-archive")},
    )
    assert response.status_code == 400
    assert "traversal" in response.json()["detail"].lower()


def test_upload_rejects_windows_backslash_traversal(client: TestClient) -> None:
    traversal_zip = _build_minimal_zip_apk(entries={"..\\evil.dll": b"bad"})
    response = client.post(
        "/api/v1/uploads",
        files={"file": ("winzipslip.apk", traversal_zip, "application/vnd.android.package-archive")},
    )
    assert response.status_code == 400
    assert "traversal" in response.json()["detail"].lower()


def test_upload_rejects_oversized_file(client: TestClient) -> None:
    # Fixture configures max_upload_size_mb=1
    oversized = b"PK\x03\x04" + (b"0" * (1024 * 1024 + 128))
    response = client.post(
        "/api/v1/uploads",
        files={"file": ("huge.apk", oversized, "application/vnd.android.package-archive")},
    )
    assert response.status_code == 413
    assert "exceeds" in response.json()["detail"].lower()


def test_inspect_zip_archive_safety_rejects_zip_bomb_ratio(tmp_path: Path) -> None:
    bomb_path = tmp_path / "bomb.apk"
    # 12 MiB of zeros compresses down to ~12 KiB (ratio > 100:1)
    with zipfile.ZipFile(bomb_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("zeros.bin", b"\x00" * (12 * 1024 * 1024))

    with pytest.raises(FileValidationError, match="compression ratio|ZIP bomb"):
        inspect_zip_archive_safety(bomb_path)


def test_upload_rejects_zip_with_symlink_member(client: TestClient) -> None:
    import stat

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        info = zipfile.ZipInfo("evil_link")
        info.external_attr = (stat.S_IFLNK | 0o777) << 16
        zf.writestr(info, b"/etc/passwd")
    response = client.post(
        "/api/v1/uploads",
        files={"file": ("symlink.apk", buf.getvalue(), "application/vnd.android.package-archive")},
    )
    assert response.status_code == 400
    assert "symbolic link" in response.json()["detail"].lower()
