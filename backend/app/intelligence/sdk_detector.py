"""Deterministic SDK & tracker signature detection engine (Phase 4).

Important principles:
- Neutral descriptions: analytics, crash reporting, networking, and advertising SDKs
  are common in legitimate apps and are NOT labeled malicious.
- Matches reproducible package prefixes or manifest component hints with explicit
  evidence and confidence levels.
- Never claims actual network transmission or data collection occurred at runtime.
"""

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class SDKSignature:
    sdk_id: str
    sdk_name: str
    category: str  # Analytics | Advertising | Crash reporting | Attribution | Networking | Social integration
    vendor: str
    prefixes: tuple[str, ...]
    purpose_note: str
    doc_url: str

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["prefixes"] = list(self.prefixes)
        return data


SDK_CATALOG: tuple[SDKSignature, ...] = (
    SDKSignature(
        sdk_id="firebase_analytics",
        sdk_name="Firebase Analytics",
        category="Analytics",
        vendor="Google",
        prefixes=("com.google.firebase.analytics", "com.google.android.gms.measurement"),
        purpose_note="App usage, event, and engagement measurement configured by the developer.",
        doc_url="https://firebase.google.com/docs/analytics",
    ),
    SDKSignature(
        sdk_id="google_analytics",
        sdk_name="Google Analytics",
        category="Analytics",
        vendor="Google",
        prefixes=("com.google.android.gms.analytics", "com.google.analytics"),
        purpose_note="Legacy usage and session analytics SDK.",
        doc_url="https://developers.google.com/analytics",
    ),
    SDKSignature(
        sdk_id="mixpanel",
        sdk_name="Mixpanel",
        category="Analytics",
        vendor="Mixpanel",
        prefixes=("com.mixpanel.android",),
        purpose_note="Product analytics and user-event funnels.",
        doc_url="https://docs.mixpanel.com/docs/tracking-methods/sdks/android",
    ),
    SDKSignature(
        sdk_id="amplitude",
        sdk_name="Amplitude",
        category="Analytics",
        vendor="Amplitude",
        prefixes=("com.amplitude.api", "com.amplitude.android"),
        purpose_note="Product usage and cohort analytics SDK.",
        doc_url="https://amplitude.com/docs/sdks/analytics/android",
    ),
    SDKSignature(
        sdk_id="flurry",
        sdk_name="Flurry Analytics",
        category="Analytics",
        vendor="Yahoo / Flurry",
        prefixes=("com.flurry.android",),
        purpose_note="Mobile analytics and audience insights SDK.",
        doc_url="https://developer.yahoo.com/flurry/",
    ),
    SDKSignature(
        sdk_id="admob",
        sdk_name="Google AdMob / Mobile Ads",
        category="Advertising",
        vendor="Google",
        prefixes=("com.google.android.gms.ads", "com.google.ads"),
        purpose_note="Displays advertisements and measures ad impressions/clicks.",
        doc_url="https://developers.google.com/admob/android/quick-start",
    ),
    SDKSignature(
        sdk_id="meta_audience_network",
        sdk_name="Meta Audience Network",
        category="Advertising",
        vendor="Meta",
        prefixes=("com.facebook.ads",),
        purpose_note="Ad mediation and display advertising SDK.",
        doc_url="https://www.facebook.com/audiencenetwork/",
    ),
    SDKSignature(
        sdk_id="unity_ads",
        sdk_name="Unity Ads",
        category="Advertising",
        vendor="Unity",
        prefixes=("com.unity3d.ads", "com.unity3d.services.ads"),
        purpose_note="In-app video/interstitial advertising SDK commonly used in games.",
        doc_url="https://docs.unity.com/ads/",
    ),
    SDKSignature(
        sdk_id="applovin",
        sdk_name="AppLovin",
        category="Advertising",
        vendor="AppLovin",
        prefixes=("com.applovin.sdk", "com.applovin.mediation"),
        purpose_note="Mobile ad monetization and mediation platform.",
        doc_url="https://developers.applovin.com/",
    ),
    SDKSignature(
        sdk_id="ironsource",
        sdk_name="ironSource",
        category="Advertising",
        vendor="Unity / ironSource",
        prefixes=("com.ironsource.mediationsdk",),
        purpose_note="Ad mediation and monetization SDK.",
        doc_url="https://developers.is.com/",
    ),
    SDKSignature(
        sdk_id="firebase_crashlytics",
        sdk_name="Firebase Crashlytics",
        category="Crash reporting",
        vendor="Google",
        prefixes=("com.google.firebase.crashlytics", "com.crashlytics.android"),
        purpose_note="Collects crash stack traces and diagnostics to help developers fix bugs.",
        doc_url="https://firebase.google.com/docs/crashlytics",
    ),
    SDKSignature(
        sdk_id="sentry",
        sdk_name="Sentry",
        category="Crash reporting",
        vendor="Sentry",
        prefixes=("io.sentry",),
        purpose_note="Error tracking and performance monitoring SDK.",
        doc_url="https://docs.sentry.io/platforms/android/",
    ),
    SDKSignature(
        sdk_id="bugsnag",
        sdk_name="Bugsnag",
        category="Crash reporting",
        vendor="SmartBear / Bugsnag",
        prefixes=("com.bugsnag.android",),
        purpose_note="Application stability and crash diagnostics SDK.",
        doc_url="https://docs.bugsnag.com/platforms/android/",
    ),
    SDKSignature(
        sdk_id="appsflyer",
        sdk_name="AppsFlyer",
        category="Attribution",
        vendor="AppsFlyer",
        prefixes=("com.appsflyer",),
        purpose_note="Install attribution and campaign measurement SDK.",
        doc_url="https://dev.appsflyer.com/hc/docs/android-sdk-reference",
    ),
    SDKSignature(
        sdk_id="adjust",
        sdk_name="Adjust",
        category="Attribution",
        vendor="Adjust",
        prefixes=("com.adjust.sdk",),
        purpose_note="Marketing attribution and install measurement SDK.",
        doc_url="https://dev.adjust.com/en/sdk/android",
    ),
    SDKSignature(
        sdk_id="branch",
        sdk_name="Branch",
        category="Attribution",
        vendor="Branch",
        prefixes=("io.branch.referral",),
        purpose_note="Deep linking and referral attribution SDK.",
        doc_url="https://help.branch.io/developers-hub/docs/android-basic-integration",
    ),
    SDKSignature(
        sdk_id="okhttp",
        sdk_name="OkHttp",
        category="Networking",
        vendor="Square",
        prefixes=("okhttp3", "com.squareup.okhttp"),
        purpose_note="HTTP client library used for standard network communication.",
        doc_url="https://square.github.io/okhttp/",
    ),
    SDKSignature(
        sdk_id="retrofit",
        sdk_name="Retrofit",
        category="Networking",
        vendor="Square",
        prefixes=("retrofit2", "com.squareup.retrofit"),
        purpose_note="Type-safe REST API client built on OkHttp.",
        doc_url="https://square.github.io/retrofit/",
    ),
    SDKSignature(
        sdk_id="volley",
        sdk_name="Volley",
        category="Networking",
        vendor="Google",
        prefixes=("com.android.volley",),
        purpose_note="Android HTTP networking queue library.",
        doc_url="https://google.github.io/volley/",
    ),
    SDKSignature(
        sdk_id="facebook_sdk",
        sdk_name="Meta / Facebook SDK",
        category="Social integration",
        vendor="Meta",
        prefixes=("com.facebook.login", "com.facebook.FacebookSdk", "com.facebook.share"),
        purpose_note="Social login, sharing, or Meta platform integration.",
        doc_url="https://developers.facebook.com/docs/android/",
    ),
    SDKSignature(
        sdk_id="google_signin",
        sdk_name="Google Sign-In",
        category="Social integration",
        vendor="Google",
        prefixes=("com.google.android.gms.auth.api.signin",),
        purpose_note="Google account sign-in integration.",
        doc_url="https://developers.google.com/identity/sign-in/android",
    ),
)


@dataclass
class DetectedSDK:
    sdk_id: str
    sdk_name: str
    category: str
    vendor: str
    matched_evidence: str
    confidence: str  # high | medium | low
    privacy_note: str
    doc_url: str
    source: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _matches_prefix(candidate: str, sig_prefix: str) -> bool:
    c = candidate.lower().strip()
    p = sig_prefix.lower().strip()
    # Only match exact package or child packages under the SDK signature prefix;
    # never match a broader parent namespace (avoids com.google.firebase -> crashlytics FPs).
    return c == p or c.startswith(p + ".")


def detect_sdks(
    package_prefixes: list[str],
    manifest_components: list[str] | None = None,
    manifest_metadata_keys: list[str] | None = None,
) -> list[DetectedSDK]:
    """Detect known SDK signatures from DEX package prefixes and optional manifest hints."""
    detected: list[DetectedSDK] = []
    comp_list = [c for c in (manifest_components or []) if c]
    meta_list = [m for m in (manifest_metadata_keys or []) if m]

    for sig in SDK_CATALOG:
        matched_dex: str | None = None
        for prefix in package_prefixes:
            for sig_prefix in sig.prefixes:
                if _matches_prefix(prefix, sig_prefix):
                    matched_dex = f"DEX prefix match: {prefix} ({sig_prefix})"
                    break
            if matched_dex:
                break

        if matched_dex:
            detected.append(
                DetectedSDK(
                    sdk_id=sig.sdk_id,
                    sdk_name=sig.sdk_name,
                    category=sig.category,
                    vendor=sig.vendor,
                    matched_evidence=matched_dex,
                    confidence="high",
                    privacy_note=sig.purpose_note,
                    doc_url=sig.doc_url,
                    source="dex_package_signature",
                )
            )
            continue

        # Lower-confidence manifest hint fallback (e.g., if DEX is unavailable/stripped)
        matched_manifest: str | None = None
        for comp in comp_list:
            low_comp = comp.lower()
            if any(p.lower() in low_comp for p in sig.prefixes):
                matched_manifest = f"Manifest component hint: {comp}"
                break
        if not matched_manifest:
            for mkey in meta_list:
                low_key = mkey.lower()
                if any(p.lower() in low_key for p in sig.prefixes):
                    matched_manifest = f"Manifest meta-data hint: {mkey}"
                    break

        if matched_manifest:
            detected.append(
                DetectedSDK(
                    sdk_id=sig.sdk_id,
                    sdk_name=sig.sdk_name,
                    category=sig.category,
                    vendor=sig.vendor,
                    matched_evidence=matched_manifest,
                    confidence="medium",
                    privacy_note=sig.purpose_note,
                    doc_url=sig.doc_url,
                    source="manifest_hint",
                )
            )

    return detected
