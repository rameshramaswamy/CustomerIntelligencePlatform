from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        
        # 1. Prevent MIME-sniffing (Force browser to trust Content-Type)
        response.headers["X-Content-Type-Options"] = "nosniff"
        
        # 2. Prevent Clickjacking (Don't allow embedding in iframes)
        response.headers["X-Frame-Options"] = "DENY"
        
        # 3. Cross-Site Scripting Protection (Legacy browsers)
        response.headers["X-XSS-Protection"] = "1; mode=block"
        
        # 4. Strict Transport Security (Force HTTPS)
        # Only enable in Prod to avoid breaking local dev
        # response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        
        # 5. Content Security Policy (Restrict resources)
        response.headers["Content-Security-Policy"] = "default-src 'self'; frame-ancestors 'none';"
        
        return response