from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response


class OWASPSecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    OWASP Recommended Security Headers Middleware.
    Applies Defense-In-Depth HTTP security headers to all incoming/outgoing web responses.
    """
    async def dispatch(self, request: Request, call_next) -> Response:
        # Pass OPTIONS preflight requests directly to CORS middleware
        if request.method == "OPTIONS":
            return await call_next(request)

        response = await call_next(request)

        # 1. Content Security Policy (CSP)
        response.headers["Content-Security-Policy"] = (
            "default-src 'self' http: https: data: blob: 'unsafe-inline' 'unsafe-eval'; "
            "script-src 'self' 'unsafe-inline' 'unsafe-eval'; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "img-src 'self' data: blob: https: http:; "
            "font-src 'self' data: https://fonts.gstatic.com; "
            "connect-src 'self' ws: wss: http: https:; "
            "frame-ancestors 'none';"
        )

        # 2. Prevent Clickjacking
        response.headers["X-Frame-Options"] = "DENY"

        # 3. Prevent MIME-type Sniffing
        response.headers["X-Content-Type-Options"] = "nosniff"

        # 4. Strict Referrer Policy
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

        # 5. Restrict Unused Browser Features & Sensors
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=(), payment=()"

        # 6. XSS Protection for legacy browsers
        response.headers["X-XSS-Protection"] = "1; mode=block"

        return response
