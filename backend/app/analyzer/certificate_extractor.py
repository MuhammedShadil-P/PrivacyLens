"""APK signing scheme and X.509 certificate metadata extractor."""

import hashlib
from typing import Optional

from app.analyzer.models import CertificateEntry, SigningInfoResult


def _safe_bool_call(obj, method_name: str) -> Optional[bool]:
    fn = getattr(obj, method_name, None)
    if not callable(fn):
        return None
    try:
        value = fn()
        return bool(value) if value is not None else None
    except Exception:
        return None


def _parse_der_certificate(der_bytes: bytes, schemes: list[str], source: str) -> CertificateEntry:
    sha256_fp = hashlib.sha256(der_bytes).hexdigest()
    sha1_fp = hashlib.sha1(der_bytes).hexdigest()

    try:
        from asn1crypto import x509

        cert = x509.Certificate.load(der_bytes)
        tbs = cert["tbs_certificate"]
        subject = tbs["subject"].human_friendly or None
        issuer = tbs["issuer"].human_friendly or None
        serial_int = tbs["serial_number"].native
        serial_hex = hex(serial_int) if serial_int is not None else None
        validity = tbs["validity"]
        not_before = validity["not_before"].native.isoformat() if validity["not_before"].native else None
        not_after = validity["not_after"].native.isoformat() if validity["not_after"].native else None
        sig_algo = cert["signature_algorithm"]["algorithm"].native

        return CertificateEntry(
            status="extracted",
            subject=subject,
            issuer=issuer,
            serial_number=serial_hex,
            valid_from=not_before,
            valid_until=not_after,
            sha256_fingerprint=sha256_fp,
            sha1_fingerprint=sha1_fp,
            signature_algorithm=str(sig_algo) if sig_algo else None,
            signature_schemes=schemes,
            notes=(
                "Metadata extracted statically from signing block/certificate. "
                "Presence of a certificate does NOT prove an app is trustworthy."
            ),
            source=source,
        )
    except Exception:
        return CertificateEntry(
            status="malformed",
            sha256_fingerprint=sha256_fp,
            sha1_fingerprint=sha1_fp,
            signature_schemes=schemes,
            notes=(
                "Certificate bytes were present but could not be decoded as a valid X.509 certificate."
            ),
            source=source,
        )


def extract_signing_info(androguard_apk) -> SigningInfoResult:
    """Extract APK signing schemes (v1/v2/v3/v3.1) and certificate metadata safely."""
    if androguard_apk is None:
        return SigningInfoResult(
            status="unavailable",
            notes=["Signing metadata unavailable because Androguard could not open the APK."],
        )

    v1 = _safe_bool_call(androguard_apk, "is_signed_v1")
    v2 = _safe_bool_call(androguard_apk, "is_signed_v2")
    v3 = _safe_bool_call(androguard_apk, "is_signed_v3")
    v3_1 = _safe_bool_call(androguard_apk, "is_signed_v31")

    schemes_present = {"v1": v1, "v2": v2, "v3": v3, "v3_1": v3_1}
    notes: list[str] = []

    certs_by_fp: dict[str, CertificateEntry] = {}
    extractors: list[tuple[str, str, str]] = [
        ("v3_1", "get_certificates_der_v31", "APK Signature Scheme v3.1"),
        ("v3", "get_certificates_der_v3", "APK Signature Scheme v3"),
        ("v2", "get_certificates_der_v2", "APK Signature Scheme v2"),
    ]

    saw_malformed = False
    for scheme_key, method_name, source_label in extractors:
        fn = getattr(androguard_apk, method_name, None)
        if not callable(fn):
            continue
        try:
            der_list = fn() or []
        except Exception:
            notes.append(f"{source_label} certificate block could not be parsed.")
            saw_malformed = True
            continue

        for der_bytes in der_list:
            if not isinstance(der_bytes, (bytes, bytearray)):
                continue
            entry = _parse_der_certificate(bytes(der_bytes), [scheme_key], source_label)
            if entry.status == "malformed":
                saw_malformed = True
            key = entry.sha256_fingerprint or f"{scheme_key}-{len(certs_by_fp)}"
            if key in certs_by_fp:
                if scheme_key not in certs_by_fp[key].signature_schemes:
                    certs_by_fp[key].signature_schemes.append(scheme_key)
            else:
                certs_by_fp[key] = entry

    # v1 JAR signature certificates (fallback or supplement)
    v1_fn = getattr(androguard_apk, "get_certificates", None)
    if callable(v1_fn):
        try:
            for cert_obj in v1_fn() or []:
                der_bytes = cert_obj.dump()
                entry = _parse_der_certificate(der_bytes, ["v1"], "JAR Signature (v1 / META-INF)")
                if entry.status == "malformed":
                    saw_malformed = True
                key = entry.sha256_fingerprint or f"v1-{len(certs_by_fp)}"
                if key in certs_by_fp:
                    if "v1" not in certs_by_fp[key].signature_schemes:
                        certs_by_fp[key].signature_schemes.append("v1")
                else:
                    certs_by_fp[key] = entry
        except Exception:
            if v1:
                notes.append("JAR v1 signature files detected, but certificate decoding failed.")
                saw_malformed = True

    certs = list(certs_by_fp.values())
    any_scheme = any(flag is True for flag in schemes_present.values())

    if certs:
        notes.append(
            "Certificate metadata extracted statically. Signing proves key consistency only, "
            "not that an app is benign or trustworthy."
        )
        return SigningInfoResult(
            status="partial" if saw_malformed else "complete",
            schemes_present=schemes_present,
            certificates=certs,
            notes=notes,
        )

    if saw_malformed:
        return SigningInfoResult(
            status="partial",
            schemes_present=schemes_present,
            certificates=[
                CertificateEntry(
                    status="malformed",
                    notes="Signing block present but certificate metadata could not be decoded.",
                    source="APK signing metadata",
                )
            ],
            notes=notes,
        )

    if not any_scheme:
        notes.append("No v1/v2/v3/v3.1 APK signatures detected in this archive.")
        return SigningInfoResult(
            status="unavailable",
            schemes_present=schemes_present,
            certificates=[],
            notes=notes,
        )

    notes.append("Signature scheme indicator present, but no X.509 certificates were extractable.")
    return SigningInfoResult(
        status="partial",
        schemes_present=schemes_present,
        certificates=[],
        notes=notes,
    )
