"""Cloudflare Turnstile verification for the mobile app's register/login
forms (api.views.register, api.views.login). The mobile app has no
official Turnstile SDK, so the widget is embedded via a WebView pointed at
api.views_turnstile.TurnstileChallengeView -- see
bilMobile/lib/core/widgets/turnstile_inline_widget.dart."""
import logging

import requests
from django.conf import settings

logger = logging.getLogger("api.turnstile")

_VERIFY_URL = "https://challenges.cloudflare.com/turnstile/v0/siteverify"
_TIMEOUT_SECONDS = 5


def verify_token(token, remote_ip=None):
    """Checks a Turnstile response token against Cloudflare's siteverify API.

    Returns True unverified (disabled) when TURNSTILE_SECRET_KEY is blank --
    see the setting's own comment. Fails closed on any network error or
    non-success response, since this is a security control, not a
    convenience feature.
    """
    if not settings.TURNSTILE_SECRET_KEY:
        return True
    if not token:
        return False

    payload = {"secret": settings.TURNSTILE_SECRET_KEY, "response": token}
    if remote_ip:
        payload["remoteip"] = remote_ip

    try:
        response = requests.post(_VERIFY_URL, data=payload, timeout=_TIMEOUT_SECONDS)
        response.raise_for_status()
        return bool(response.json().get("success"))
    except Exception:
        logger.warning("verify_token: Cloudflare siteverify call failed", exc_info=True)
        return False
