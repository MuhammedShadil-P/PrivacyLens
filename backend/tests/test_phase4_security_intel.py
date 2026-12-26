"""Phase 4 tests: DEX static inspection, SDK detection, App Identity & Clone Watch, APIs."""

from pathlib import Path
import zipfile

from fastapi.testclient import TestClient

from app.analyzer.dex_inspector import inspect_dex_files
from app.intelligence.identity import compare_app_identity, evaluate_against_references
from app.intelligence.sdk_detector import detect_sdks


def _make_apk_with_dex(tmp_path: Path, dex_name: str, dex_bytes: bytes) -> Path:
    apk = tmp_path / "phase4_test.apk"
    with zipfile.ZipFile(apk, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("AndroidManifest.xml", b"<manifest package='org.test.p4'/>")
        zf.writestr(dex_name, dex_bytes)
    return apk


def test_dex_inspector_fallback_detects_prefixes_and_api_references(tmp_path: Path) -> None:
    # Minimal synthetic bytes starting with valid DEX magic header (`dex\n035\x00`).
    # Androguard rejects truncated structure, exercising our bounded string-scan fallback honestly.
    payload = (
        b"dex\n035\x00"
        + b"\x00" * 32
        + b"Lcom/google/firebase/analytics/FirebaseAnalytics;"
        + b"Lokhttp3/OkHttpClient;"
        + b"Landroid/location/LocationManager;"
        + b"Ldalvik/system/DexClassLoader;"
        + b"addJavascriptInterface"
    )
    apk = _make_apk_with_dex(tmp_path, "classes.dex", payload)
    result = inspect_dex_files(apk)

    assert result.status == "partial"
    assert result.dex_count == 1
    assert result.dex_files[0].parser_mode == "string_scan_fallback"
    assert any("com.google.firebase" in p for p in result.package_prefixes)
    assert any("okhttp3.OkHttpClient" in p or "okhttp3" in p for p in result.package_prefixes)

    sigs = {ev.api_signature for ev in result.code_evidence}
    assert "android/location/LocationManager" in sigs
    assert "dalvik/system/DexClassLoader" in sigs
    assert "addJavascriptInterface" in sigs
    assert any("does NOT prove runtime" in n for n in result.notes)


def test_dex_inspector_handles_invalid_and_missing_dex(tmp_path: Path) -> None:
    bad_apk = _make_apk_with_dex(tmp_path, "classes.dex", b"NOT_A_DEX_HEADER")
    bad_res = inspect_dex_files(bad_apk)
    assert bad_res.status == "failed"
    assert bad_res.dex_files[0].status == "malformed"

    no_dex = tmp_path / "nodex.apk"
    with zipfile.ZipFile(no_dex, "w") as zf:
        zf.writestr("AndroidManifest.xml", b"<manifest/>")
    none_res = inspect_dex_files(no_dex)
    assert none_res.status == "unavailable"
    assert none_res.dex_count == 0


def test_sdk_detector_matches_dex_prefixes_and_manifest_hints() -> None:
    sdks = detect_sdks(
        package_prefixes=[
            "com.google.firebase.analytics",
            "com.google.android.gms.ads",
            "okhttp3.OkHttpClient",
            "io.sentry.android",
        ],
        manifest_components=["com.facebook.login.CustomTabActivity"],
    )
    ids = {s.sdk_id: s for s in sdks}
    assert "firebase_analytics" in ids and ids["firebase_analytics"].confidence == "high"
    assert "firebase_crashlytics" not in ids  # must NOT false-positive on sibling namespace
    assert "admob" in ids
    assert "okhttp" in ids
    assert "sentry" in ids
    assert "facebook_sdk" in ids and ids["facebook_sdk"].source == "manifest_hint"
    assert ids["facebook_sdk"].confidence == "medium"

    # Parent namespace alone must NOT falsely match child SDKs
    parent_only = detect_sdks(package_prefixes=["com.google.firebase", "com.google.android.gms"])
    assert parent_only == []


def test_identity_comparison_clone_indicators_and_exact_match() -> None:
    exact = compare_app_identity(
        target_name="Simple Calculator",
        target_package="com.demo.simplecalculator",
        target_cert_sha256="a" * 64,
        ref_name="Simple Calculator (DEMO)",
        ref_package="com.demo.simplecalculator",
        ref_cert_sha256="a" * 64,
        ref_verification_status="verified",
    )
    assert exact.status == "matches_reference"
    assert exact.package_matches is True
    assert exact.certificate_matches is True

    imposter = compare_app_identity(
        target_name="Simple Calculator Pro",
        target_package="com.fake.calc.pro",
        target_cert_sha256="f" * 64,
        ref_name="Simple Calculator (DEMO)",
        ref_package="com.demo.simplecalculator",
        ref_cert_sha256="a" * 64,
        ref_verification_status="demo",
    )
    assert imposter.status == "clone_indicator_review"
    codes = {f.code for f in imposter.findings}
    assert "package_id_differs" in codes
    assert "name_similarity_detected" in codes
    assert "certificate_differs_from_reference" in codes
    assert "NOT proof" in imposter.uncertainty_note

    missing = evaluate_against_references("Unique App", "org.unique.app", None, [])
    assert missing["status"] == "reference_unavailable"


def test_phase4_api_endpoints_and_validation(client: TestClient) -> None:
    # SDK catalog
    catalog = client.get("/api/v1/sdks/catalog")
    assert catalog.status_code == 200
    assert catalog.json()["total"] >= 18
    assert "Analytics" in catalog.json()["categories"]

    filtered = client.get("/api/v1/sdks/catalog", params={"category": "Advertising", "q": "admob"})
    assert filtered.status_code == 200
    assert filtered.json()["total"] == 1

    # Identity references (3 DEMO seeded)
    refs = client.get("/api/v1/identity/references")
    assert refs.status_code == 200
    assert refs.json()["total"] == 3
    assert all(r["is_demo"] is True for r in refs.json()["items"])

    # Invalid cert fingerprint rejected cleanly
    bad_ref = client.post(
        "/api/v1/identity/references",
        json={"package_name": "com.example.bad", "display_name": "Bad Ref", "expected_cert_sha256": "xyz"},
    )
    assert bad_ref.status_code == 400

    # Valid custom reference + compare
    created = client.post(
        "/api/v1/identity/references",
        json={
            "package_name": "org.acme.wallet",
            "display_name": "Acme Wallet",
            "expected_cert_sha256": "1" * 64,
        },
    )
    assert created.status_code == 201
    ref_id = created.json()["id"]

    cmp_res = client.post(
        "/api/v1/identity/compare",
        json={
            "reference_id": ref_id,
            "target_name": "Acme Wallet Free",
            "target_package": "com.other.wallet",
            "target_cert_sha256": "2" * 64,
        },
    )
    assert cmp_res.status_code == 200
    assert cmp_res.json()["result"]["status"] == "clone_indicator_review"

    # Per-analysis Phase 4 endpoints
    calc = next(a for a in client.get("/api/v1/analyses").json()["items"] if a["package_name"] == "com.demo.simplecalculator")
    assert client.get(f"/api/v1/analyses/{calc['id']}/dex").status_code == 200
    assert client.get(f"/api/v1/analyses/{calc['id']}/sdks").status_code == 200
    assert client.get(f"/api/v1/analyses/{calc['id']}/identity").status_code == 200
