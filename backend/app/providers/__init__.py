"""External app-store metadata providers (Google Play & F-Droid).

Honesty rules:
- Google Play disclosures and F-Droid metadata are NOT APK binary analyses.
- Never fabricate SDK detections, trackers, DEX findings, or certificates without an APK binary.
- When no permissions are returned by a provider, mark permissions_status='unavailable', never 'safe'.
"""
