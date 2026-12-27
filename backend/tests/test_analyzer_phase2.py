"""Comprehensive Phase 2 static APK analyzer, worker, and API integration tests.

Note: Synthetic XML-manifest APK archives created in these tests are clearly labeled
synthetic test fixtures — they never use private user APKs.
"""

import io
from pathlib import Path
import subprocess
from unittest.mock import patch
import zipfile

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.analyzer.certificate_extractor import _parse_der_certificate, extract_signing_info
from app.analyzer.orchestrator import analyze_apk_file
from app.analyzer.worker import persist_analysis_payload, run_isolated_subprocess
from app.models import APKFile, AnalysisJob

SYNTHETIC_FULL_MANIFEST = """<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="org.privacylens.synthetic.testapp"
    android:versionCode="42"
    android:versionName="2.3.0"
    android:compileSdkVersion="34"
    platformBuildVersionName="14">
    <uses-sdk android:minSdkVersion="24" android:targetSdkVersion="34" android:maxSdkVersion="35" />
    <uses-permission android:name="android.permission.INTERNET" />
    <uses-permission android:name="android.permission.INTERNET" />
    <uses-permission android:name="android.permission.ACCESS_COARSE_LOCATION" android:maxSdkVersion="30" />
    <uses-permission-sdk-23 android:name="android.permission.CAMERA" />
    <application android:label="Synthetic Test App" android:debuggable="false" android:allowBackup="true">
        <meta-data android:name="fixture.origin" android:value="synthetic-pytest" />
        <activity android:name=".MainActivity" android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
        <service android:name=".SyncService" android:exported="false" android:permission="org.privacylens.BIND_SYNC" />
        <receiver android:name=".BootReceiver">
            <intent-filter>
                <action android:name="android.intent.action.BOOT_COMPLETED" />
            </intent-filter>
        </receiver>
        <provider android:name=".DataProvider" android:exported="false" />
    </application>
</manifest>
"""

SYNTHETIC_MINIMAL_MANIFEST = """<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="org.privacylens.synthetic.minimal">
    <application />
</manifest>
"""


def _write_synthetic_apk(target: Path, entries: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, data in entries.items():
            zf.writestr(name, data)
    raw = buf.getvalue()
    target.write_bytes(raw)
    return raw


def test_analyze_valid_synthetic_apk_extracts_all_sections(tmp_path: Path) -> None:
    apk_path = tmp_path / "synthetic_valid.apk"
    _write_synthetic_apk(
        apk_path,
        {
            "AndroidManifest.xml": SYNTHETIC_FULL_MANIFEST.encode("utf-8"),
            "classes.dex": b"dex\n035\x00synthetic",
        },
    )

    result = analyze_apk_file(apk_path)
    assert result.overall_status == "completed"
    assert result.manifest_present is True
    assert result.package_name == "org.privacylens.synthetic.testapp"
    assert result.app_label == "Synthetic Test App"
    assert result.version_name == "2.3.0"
    assert result.version_code == 42
    assert result.min_sdk == 24
    assert result.target_sdk == 34
    assert result.max_sdk == 35
    assert result.compile_sdk == 34
    assert result.platform_build_version == "14"
    assert result.fingerprint is not None
    assert len(result.fingerprint.sha256_hash) == 64

    # Duplicate INTERNET permission must be deduplicated with occurrence_count=2
    perm_map = {p.permission_name: p for p in result.permissions}
    assert set(perm_map.keys()) == {
        "android.permission.INTERNET",
        "android.permission.ACCESS_COARSE_LOCATION",
        "android.permission.CAMERA",
    }
    assert perm_map["android.permission.INTERNET"].occurrence_count == 2
    assert perm_map["android.permission.ACCESS_COARSE_LOCATION"].max_sdk_version == 30
    assert perm_map["android.permission.CAMERA"].source_element == "uses-permission-sdk-23"

    # Components: activity, service, receiver, provider
    comp_map = {c.name: c for c in result.components}
    assert comp_map["org.privacylens.synthetic.testapp.MainActivity"].component_type == "activity"
    assert comp_map["org.privacylens.synthetic.testapp.MainActivity"].exported_status == "true"
    assert comp_map["org.privacylens.synthetic.testapp.SyncService"].permission == "org.privacylens.BIND_SYNC"
    # Receiver lacks explicit exported attribute on targetSdk 34 -> unknown (never guessed!)
    assert comp_map["org.privacylens.synthetic.testapp.BootReceiver"].exported_status == "unknown"
    assert comp_map["org.privacylens.synthetic.testapp.DataProvider"].component_type == "provider"


def test_analyze_missing_manifest_reports_unavailable_cleanly(tmp_path: Path) -> None:
    apk_path = tmp_path / "no_manifest.apk"
    _write_synthetic_apk(apk_path, {"META-INF/TEST.TXT": b"no manifest here"})

    result = analyze_apk_file(apk_path)
    assert result.overall_status == "failed"
    assert result.manifest_present is False
    assert result.error_code == "manifest_missing"
    assert result.extraction_status["manifest"] == "unavailable"


def test_analyze_malformed_manifest_never_crashes(tmp_path: Path) -> None:
    apk_path = tmp_path / "bad_manifest.apk"
    _write_synthetic_apk(apk_path, {"AndroidManifest.xml": b"\xff\xfe<broken><manifest"})

    result = analyze_apk_file(apk_path)
    assert result.overall_status == "failed"
    assert result.manifest_present is True
    assert result.error_code == "manifest_malformed"
    assert result.extraction_status["manifest"] == "failed"


def test_analyze_missing_metadata_stays_none_not_fabricated(tmp_path: Path) -> None:
    apk_path = tmp_path / "minimal.apk"
    _write_synthetic_apk(apk_path, {"AndroidManifest.xml": SYNTHETIC_MINIMAL_MANIFEST.encode("utf-8")})

    result = analyze_apk_file(apk_path)
    assert result.overall_status == "completed"
    assert result.package_name == "org.privacylens.synthetic.minimal"
    assert result.app_label is None
    assert result.version_name is None
    assert result.version_code is None
    assert result.min_sdk is None
    assert result.target_sdk is None

    fields = {f.key: f for f in result.metadata_fields}
    assert fields["version_name"].status == "unavailable"
    assert fields["min_sdk"].value is None


def test_analyze_corrupted_zip_fails_safely(tmp_path: Path) -> None:
    apk_path = tmp_path / "corrupt.apk"
    apk_path.write_bytes(b"PK\x03\x04corrupted-garbage-payload")

    result = analyze_apk_file(apk_path)
    assert result.overall_status == "failed"
    assert result.error_code == "corrupted_zip"


def test_malformed_certificate_bytes_marked_malformed() -> None:
    cert = _parse_der_certificate(b"not-a-valid-x509-der", ["v2"], "APK Signature Scheme v2")
    assert cert.status == "malformed"
    assert cert.sha256_fingerprint is not None
    assert cert.subject is None


def test_missing_signing_info_distinguishes_unavailable() -> None:
    class UnsignedMockApk:
        def is_signed_v1(self) -> bool:
            return False

        def is_signed_v2(self) -> bool:
            return False

        def is_signed_v3(self) -> bool:
            return False

        def is_signed_v31(self) -> bool:
            return False

        def get_certificates(self):
            return []

    info = extract_signing_info(UnsignedMockApk())
    assert info.status == "unavailable"
    assert info.certificates == []


def test_worker_subprocess_timeout_returns_safe_failure(tmp_path: Path) -> None:
    dummy = tmp_path / "slow.apk"
    dummy.write_bytes(b"PK\x03\x04")
    with patch("app.analyzer.worker.subprocess.run", side_effect=subprocess.TimeoutExpired("cmd", 5)):
        output = run_isolated_subprocess(dummy, timeout_seconds=5)
    assert output["overall_status"] == "failed"
    assert output["error_code"] == "analysis_timeout"


def test_end_to_end_upload_worker_persist_and_api_endpoints(
    client: TestClient,
    test_db_session: Session,
    tmp_path: Path,
    monkeypatch,
) -> None:
    # Keep raw binary during this test so retry/re-enqueue paths remain exercisable
    monkeypatch.setenv("AUTO_DELETE_APK_AFTER_ANALYSIS", "false")
    # 1. Upload valid synthetic APK through API
    apk_buf = io.BytesIO()
    with zipfile.ZipFile(apk_buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("AndroidManifest.xml", SYNTHETIC_FULL_MANIFEST.encode("utf-8"))
        zf.writestr("classes.dex", b"dex\n035\x00test")
    apk_bytes = apk_buf.getvalue()

    upload_resp = client.post(
        "/api/v1/uploads",
        files={"file": ("SyntheticApp.apk", apk_bytes, "application/vnd.android.package-archive")},
    )
    assert upload_resp.status_code == 201
    upload_data = upload_resp.json()
    job_id = upload_data["analysis_job_id"]
    apk_id = upload_data["id"]
    assert upload_data["analysis_status"] == "queued"

    # 2. Check status endpoint before worker runs
    status_before = client.get(f"/api/v1/analyses/{job_id}/status")
    assert status_before.status_code == 200
    assert status_before.json()["status"] == "queued"

    # 3. Run real analyzer & persist results via worker persistence layer
    job = test_db_session.get(AnalysisJob, job_id)
    apk_record = test_db_session.get(APKFile, apk_id)
    assert job is not None and apk_record is not None
    payload = analyze_apk_file(Path(apk_record.storage_path)).to_dict()
    persist_analysis_payload(test_db_session, job, apk_record, payload, duration_ms=123)

    # 4. Verify status, detail, metadata, permissions endpoints
    status_after = client.get(f"/api/v1/analyses/{job_id}/status")
    assert status_after.status_code == 200
    assert status_after.json()["status"] == "completed"
    assert status_after.json()["progress_pct"] == 100

    meta_resp = client.get(f"/api/v1/analyses/{job_id}/metadata")
    assert meta_resp.status_code == 200
    meta = meta_resp.json()
    assert meta["is_demo"] is False
    assert meta["package_name"] == "org.privacylens.synthetic.testapp"
    assert meta["version_name"] == "2.3.0"
    assert len(meta["sha256_hash"]) == 64

    perms_resp = client.get(f"/api/v1/analyses/{job_id}/permissions")
    assert perms_resp.status_code == 200
    perms = perms_resp.json()
    assert perms["total_permissions"] == 3
    # Phase 3 enriches declared permissions with neutral catalog metadata
    assert all(item["category"] is not None for item in perms["items"])
    assert all(item["sensitivity_tier"] is not None for item in perms["items"])

    detail_resp = client.get(f"/api/v1/analyses/{job_id}")
    assert detail_resp.status_code == 200
    detail = detail_resp.json()
    assert detail["is_demo"] is False
    assert detail["total_components"] == 4
    assert detail["risk_assessment"] is not None
    assert detail["risk_assessment"]["is_demo"] is False
    assert detail["risk_assessment"]["methodology_version"] == "privacy-intel-v1"
    assert detail["intelligence"] is not None

    # 5. Re-queue via retry endpoint and verify manual enqueue endpoint
    retry_resp = client.post(f"/api/v1/analyses/{job_id}/retry")
    assert retry_resp.status_code == 202
    assert retry_resp.json()["status"] == "queued"
    assert retry_resp.json()["retry_count"] == 1

    start_resp = client.post("/api/v1/analyses", json={"apk_file_id": apk_id})
    assert start_resp.status_code == 202
    assert start_resp.json()["status"] == "queued"

    # Reject starting analysis on unknown APK
    bad_start = client.post("/api/v1/analyses", json={"apk_file_id": "nonexistent-id"})
    assert bad_start.status_code == 404


def test_real_x509_der_certificate_extraction() -> None:
    import datetime
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import NameOID

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "PrivacyLens Audit Cert")])
    now = datetime.datetime.now(datetime.timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(0x1234)
        .not_valid_before(now)
        .not_valid_after(now + datetime.timedelta(days=365))
        .sign(key, hashes.SHA256())
    )
    der = cert.public_bytes(serialization.Encoding.DER)
    parsed = _parse_der_certificate(der, ["v2", "v3"], "APK Signature Scheme v2/v3")
    assert parsed.status == "extracted"
    assert parsed.subject == "Common Name: PrivacyLens Audit Cert"
    assert parsed.issuer == "Common Name: PrivacyLens Audit Cert"
    assert parsed.serial_number == "0x1234"
    assert parsed.signature_algorithm == "sha256_rsa"
    assert len(parsed.sha256_fingerprint or "") == 64
    assert len(parsed.sha1_fingerprint or "") == 40


def test_binary_axml_manifest_parsing(tmp_path: Path) -> None:
    """Build a minimal valid Android binary XML (AXML) manifest and parse via Androguard."""
    import struct

    def _string_pool(strings: list[str]) -> bytes:
        offsets = []
        data = bytearray()
        for s in strings:
            offsets.append(len(data))
            enc = s.encode("utf-16-le")
            data += struct.pack("<H", len(s)) + enc + b"\x00\x00"
        while len(data) % 4 != 0:
            data.append(0)
        header_size = 28
        strings_start = header_size + 4 * len(strings)
        chunk_size = strings_start + len(data)
        header = struct.pack(
            "<HHIIIII",
            0x0001,  # RES_STRING_POOL_TYPE
            header_size,
            chunk_size,
            len(strings),
            0,  # styleCount
            0,  # flags (UTF-16)
            strings_start,
            0,  # stylesStart
        ) if False else struct.pack(
            "<HHIIIIII",
            0x0001,
            header_size,
            chunk_size,
            len(strings),
            0,
            0,
            strings_start,
            0,
        )
        return header + b"".join(struct.pack("<I", o) for o in offsets) + bytes(data)

    strings = [
        "manifest",
        "package",
        "org.privacylens.binary.axml",
        "application",
        "uses-permission",
        "name",
        "android.permission.INTERNET",
        "http://schemas.android.com/apk/res/android",
        "android",
    ]
    idx = {s: i for i, s in enumerate(strings)}
    no_str = 0xFFFFFFFF

    def _start_ns(prefix: str, uri: str) -> bytes:
        return struct.pack("<HHIIIIII", 0x0100, 16, 24, 1, no_str, idx[prefix], idx[uri], 0)[:24]

    def _end_ns(prefix: str, uri: str) -> bytes:
        return struct.pack("<HHIIII", 0x0101, 16, 24, 1, no_str, idx[prefix]) + struct.pack("<I", idx[uri])

    def _attr(ns: int, name: str, raw_val: str) -> bytes:
        return struct.pack("<IIIHBBI", ns, idx[name], idx[raw_val], 8, 0, 0x03, idx[raw_val])

    def _start_elem(name: str, attrs: list[bytes]) -> bytes:
        attr_bytes = b"".join(attrs)
        ext = struct.pack("<IIHHHHH", no_str, idx[name], 20, 20, len(attrs), 0, 0) + struct.pack("<H", 0)
        chunk_size = 16 + len(ext) + len(attr_bytes)
        return struct.pack("<HHIII", 0x0102, 16, chunk_size, 1, no_str) + ext + attr_bytes

    def _end_elem(name: str) -> bytes:
        return struct.pack("<HHII", 0x0103, 16, 24, 1) + struct.pack("<II", no_str, idx[name])

    # Proper 24-byte start namespace chunk: type(H), hdr(H), size(I), line(I), comment(I), prefix(I), uri(I)
    ns_start = struct.pack("<HHIIIII", 0x0100, 16, 24, 1, no_str, idx["android"], idx["http://schemas.android.com/apk/res/android"])
    ns_end = struct.pack("<HHIIIII", 0x0101, 16, 24, 1, no_str, idx["android"], idx["http://schemas.android.com/apk/res/android"])
    # Attrs
    ns_android = idx["http://schemas.android.com/apk/res/android"]
    manifest_start = _start_elem("manifest", [_attr(no_str, "package", "org.privacylens.binary.axml")])
    perm_start = _start_elem("uses-permission", [_attr(ns_android, "name", "android.permission.INTERNET")])
    perm_end = _end_elem("uses-permission")
    app_start = _start_elem("application", [])
    app_end = _end_elem("application")
    manifest_end = _end_elem("manifest")

    body = _string_pool(strings) + ns_start + manifest_start + perm_start + perm_end + app_start + app_end + manifest_end + ns_end
    axml_bytes = struct.pack("<HHI", 0x0003, 8, 8 + len(body)) + body

    apk_path = tmp_path / "binary_axml.apk"
    _write_synthetic_apk(apk_path, {"AndroidManifest.xml": axml_bytes})

    result = analyze_apk_file(apk_path)
    assert result.overall_status == "completed"
    assert result.package_name == "org.privacylens.binary.axml"
    assert [p.permission_name for p in result.permissions] == ["android.permission.INTERNET"]


def test_failed_analysis_does_not_create_misleading_report(
    test_db_session: Session,
    tmp_path: Path,
) -> None:
    from app.models import Report

    apk_path = tmp_path / "missing_manifest.apk"
    _write_synthetic_apk(apk_path, {"META-INF/TEST.TXT": b"no manifest"})
    apk_rec = APKFile(
        original_filename="missing_manifest.apk",
        stored_filename="missing_manifest.apk",
        storage_path=str(apk_path),
        file_size_bytes=apk_path.stat().st_size,
        sha256_hash="0" * 64,
        is_demo=False,
    )
    test_db_session.add(apk_rec)
    test_db_session.flush()
    job = AnalysisJob(apk_file_id=apk_rec.id, status="processing", is_demo=False)
    test_db_session.add(job)
    test_db_session.commit()

    payload = analyze_apk_file(apk_path).to_dict()
    persist_analysis_payload(test_db_session, job, apk_rec, payload, duration_ms=10)

    assert job.status == "failed"
    assert test_db_session.query(Report).filter_by(analysis_job_id=job.id).first() is None


def test_worker_subprocess_crash_returns_safe_failure(tmp_path: Path) -> None:
    dummy = tmp_path / "crash.apk"
    dummy.write_bytes(b"PK\x03\x04")
    fake_proc = subprocess.CompletedProcess(args=[], returncode=-9, stdout=b"", stderr=b"secret/path")
    with patch("app.analyzer.worker.subprocess.run", return_value=fake_proc):
        output = run_isolated_subprocess(dummy, timeout_seconds=5)
    assert output["overall_status"] == "failed"
    assert output["error_code"] == "worker_subprocess_failed"
    assert "secret/path" not in output["error_message"]


def test_retry_rejects_processing_and_demo_jobs(client: TestClient, test_db_session: Session) -> None:
    from app.core.ownership import GUEST_COOKIE_NAME, _hash_guest_token

    # Establish guest cookie owner key so ownership checks pass and status/validation rules trigger
    client.patch("/api/v1/settings", json={"theme_mode": "system"})
    owner_key = f"guest:{_hash_guest_token(client.cookies[GUEST_COOKIE_NAME])}"

    # Reject retry on DEMO job
    demo_job = test_db_session.query(AnalysisJob).filter_by(is_demo=True).first()
    assert demo_job is not None
    demo_resp = client.post(f"/api/v1/analyses/{demo_job.id}/retry")
    assert demo_resp.status_code == 400

    # Reject retry while processing (409 Conflict)
    apk_rec = APKFile(
        original_filename="proc.apk",
        stored_filename="proc.apk",
        storage_path="/tmp/proc.apk",
        file_size_bytes=100,
        sha256_hash="1" * 64,
        owner_key=owner_key,
        is_demo=False,
    )
    test_db_session.add(apk_rec)
    test_db_session.flush()
    proc_job = AnalysisJob(status="processing", is_demo=False, apk_file_id=apk_rec.id, owner_key=owner_key)
    test_db_session.add(proc_job)
    test_db_session.commit()
    conflict_resp = client.post(f"/api/v1/analyses/{proc_job.id}/retry")
    assert conflict_resp.status_code == 409

    # Reject retry on missing APK ref
    orphan_job = AnalysisJob(status="failed", is_demo=False, apk_file_id=None, owner_key=owner_key)
    test_db_session.add(orphan_job)
    test_db_session.commit()
    no_apk_resp = client.post(f"/api/v1/analyses/{orphan_job.id}/retry")
    assert no_apk_resp.status_code == 400


def test_duplicate_analysis_enqueue_allowed_and_isolated(client: TestClient) -> None:
    apk_buf = io.BytesIO()
    with zipfile.ZipFile(apk_buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("AndroidManifest.xml", SYNTHETIC_MINIMAL_MANIFEST.encode("utf-8"))
    upload = client.post(
        "/api/v1/uploads",
        files={"file": ("dup.apk", apk_buf.getvalue(), "application/vnd.android.package-archive")},
    )
    assert upload.status_code == 201
    apk_id = upload.json()["id"]

    j1 = client.post("/api/v1/analyses", json={"apk_file_id": apk_id})
    j2 = client.post("/api/v1/analyses", json={"apk_file_id": apk_id})
    assert j1.status_code == 202 and j2.status_code == 202
    assert j1.json()["id"] != j2.json()["id"]
