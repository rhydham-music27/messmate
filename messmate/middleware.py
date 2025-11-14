import re
import logging
from typing import Any

try:
    import bleach  # type: ignore
except Exception:  # pragma: no cover
    bleach = None

logger = logging.getLogger(__name__)


def _clean_value(v: Any) -> Any:
    if not isinstance(v, str):
        return v
    s = v.strip()
    # Basic strip of script/style tags
    s = re.sub(r"<\s*script[^>]*>.*?<\s*/\s*script\s*>", "", s, flags=re.I|re.S)
    s = re.sub(r"<\s*style[^>]*>.*?<\s*/\s*style\s*>", "", s, flags=re.I|re.S)
    # Remove common SQL injection patterns (very light-touch)
    s = re.sub(r"(--|;|/\*|\*/|\\x27|\\x22)", " ", s)
    if bleach:
        s = bleach.clean(s, tags=[], attributes={}, strip=True)
    return s


class InputSanitizationMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        try:
            if request.GET:
                request.GET = request.GET.copy()
                for k in list(request.GET.keys()):
                    request.GET[k] = _clean_value(request.GET.get(k))
            if request.POST:
                request.POST = request.POST.copy()
                for k in list(request.POST.keys()):
                    request.POST[k] = _clean_value(request.POST.get(k))
        except Exception as e:  # pragma: no cover
            logger.warning("Sanitization error: %s", e)
        response = self.get_response(request)
        return response


class SecurityHeadersMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        response.headers.setdefault('X-Content-Type-Options', 'nosniff')
        response.headers.setdefault('X-Frame-Options', 'DENY')
        response.headers.setdefault('X-XSS-Protection', '1; mode=block')
        response.headers.setdefault('Referrer-Policy', 'strict-origin-when-cross-origin')
        # Content Security Policy
        # Allow local assets by default; explicitly allow Bootstrap from jsDelivr
        csp = (
            "default-src 'self' data:; "
            "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
            "script-src 'self' 'unsafe-inline' 'unsafe-eval' https://cdn.jsdelivr.net; "
            "img-src 'self' data:; "
            "font-src 'self' data:; "
            "connect-src 'self'; "
            "object-src 'none'; "
            "base-uri 'self'; "
            "frame-ancestors 'none'"
        )
        response.headers['Content-Security-Policy'] = csp
        return response
