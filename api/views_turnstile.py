from django.conf import settings
from django.views.generic import TemplateView


class TurnstileChallengeView(TemplateView):
    """Standalone page hosting the Turnstile widget for the mobile app's
    WebView gate (bilMobile/lib/core/widgets/turnstile_inline_widget.dart).
    Needs a real, registered origin -- an inline loadHtmlString() page has
    none, and Cloudflare checks the widget's hostname against what's
    configured for this site key."""

    template_name = "turnstile_challenge.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["turnstile_site_key"] = settings.TURNSTILE_SITE_KEY
        return context
