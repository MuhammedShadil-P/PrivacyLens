"""Optional outbound email service via Resend HTTPS API (zero extra dependencies)."""

import json
import logging
import urllib.error
import urllib.request

from app.core.config import Settings

logger = logging.getLogger("privacylens.email")


def is_email_configured(settings: Settings) -> bool:
    return bool(settings.resend_api_key.strip() and settings.email_from.strip())


def send_password_reset_email(settings: Settings, to_email: str, raw_token: str) -> bool:
    """Send a password reset email via Resend. Returns True if accepted by Resend."""
    if not is_email_configured(settings):
        return False

    reset_url = f"{settings.app_public_url.rstrip('/')}/login?reset_token={raw_token}"
    text_body = (
        "You requested a password reset for your PrivacyLens account.\n\n"
        f"Reset your password using this link (expires in {settings.password_reset_ttl_minutes} minutes):\n"
        f"{reset_url}\n\n"
        "If you did not request this, you can safely ignore this email."
    )
    payload = json.dumps(
        {
            "from": settings.email_from.strip(),
            "to": [to_email],
            "subject": "Reset your PrivacyLens password",
            "text": text_body,
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        "https://api.resend.com/emails",
        data=payload,
        headers={
            "Authorization": f"Bearer {settings.resend_api_key.strip()}",
            "Content-Type": "application/json",
            "User-Agent": "PrivacyLens/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return 200 <= resp.status < 300
    except (urllib.error.URLError, OSError) as exc:
        logger.warning("Resend password reset email failed: %s", type(exc).__name__)
        return False
