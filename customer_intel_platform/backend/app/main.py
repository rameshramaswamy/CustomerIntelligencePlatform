from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from asgi_correlation_id import CorrelationIdMiddleware
import structlog

from app.core.config import settings
from app.api.v1.endpoints.feedback import router as feedback_router
from app.core.middleware.logging import setup_logging

from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from app.core.limiter import limiter
from prometheus_fastapi_instrumentator import Instrumentator
from app.api.v1.endpoints.chat import router as chat_router

# Disable docs in production
docs_url = "/api/v1/docs" if settings.ENVIRONMENT != "production" else None
openapi_url = "/api/v1/openapi.json" if settings.ENVIRONMENT != "production" else None

# 1. Initialize Logging
setup_logging()
logger = structlog.get_logger()

app = FastAPI(
    title=settings.PROJECT_NAME,
    docs_url=docs_url,
    openapi_url=openapi_url
)

# 2. Middlewares (Order Matters)
app.add_middleware(CorrelationIdMiddleware) # Adds X-Request-ID

if settings.BACKEND_CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[str(origin) for origin in settings.BACKEND_CORS_ORIGINS],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

# 3. Global Exception Handler (Hide internal errors in Prod)
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    error_id = request.headers.get("X-Request-ID", "unknown")
    
    logger.error("unhandled_exception", error=str(exc), path=request.url.path, request_id=error_id)
    
    if settings.ENVIRONMENT == "production":
        return JSONResponse(
            status_code=500,
            content={
                "error": "Internal Server Error",
                "message": "An unexpected error occurred. Please contact support.",
                "request_id": error_id
            }
        )
    return JSONResponse(status_code=500, content={"error": str(exc)})

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Instrument metrics
instrumentator = Instrumentator(
    should_group_status_codes=False,
    should_ignore_untemplated=True,
    should_respect_env_var=True,
    excluded_handlers=["/metrics", "/health"],
)
instrumentator.instrument(app).expose(app)

# 4. Routes
app.include_router(feedback_router, prefix="/api/v1")
app.include_router(chat_router, prefix="/api/v1/chat", tags=["chat"])
@app.get("/health")
async def health_check():
    return {"status": "healthy", "version": "1.0.0"}