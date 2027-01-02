from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.responses import JSONResponse, Response
from fastapi.middleware.cors import CORSMiddleware
import logging
from app.core.operations import RateLimitMiddleware, RequestLoggingMiddleware
from app.db import init_db
from app.core.config import settings
from app.auth.register import router as register_router
from app.auth.login import router as login_router
from app.auth.session import router as session_router
from app.auth.reset import router as reset_router
from app.auth.oauth import router as oauth_router
from app.user.profile import router as profile_router
from app.accounts.router import router as accounts_router
from app.categories.router import router as categories_router
from app.transactions.router import router as transactions_router
from app.reports.category_totals import router as reports_router
from app.financial_modules import router as financial_modules_router
from app.phase6 import router as phase6_router
from app.ai.router import router as ai_router
from app.ai.financial_router import router as financial_ai_router
from app.ai.assistant_router import router as assistant_router
from app.phase11 import router as phase11_router
from app.advanced.router import router as phase12_router
from app.people_settlements.router import router as people_settlements_router
from app.drafts.router import router as drafts_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Fail closed on unsafe/incomplete production configuration.
    if settings.APP_ENV.lower() == "production":
        if not settings.SUPABASE_URL or not settings.SUPABASE_ANON_KEY:
            raise RuntimeError("Production requires SUPABASE_URL and SUPABASE_ANON_KEY.")
        if not settings.REDIS_URL:
            raise RuntimeError("Production Supabase password login throttling requires REDIS_URL.")
        if len(settings.SECRET_KEY) < 32 or settings.SECRET_KEY.startswith("LOCAL-ONLY-"):
            raise RuntimeError("Production requires a unique SECRET_KEY of at least 32 characters.")
        origins = [item.strip() for item in settings.FRONTEND_ORIGIN.split(",") if item.strip()]
        if not origins or any(not item.startswith("https://") for item in origins):
            raise RuntimeError("Production FRONTEND_ORIGIN must contain public HTTPS origins only.")
        rate_limit_backend = settings.RATE_LIMIT_BACKEND.lower()
        if rate_limit_backend == "redis":
            if not settings.REDIS_URL:
                raise RuntimeError("RATE_LIMIT_BACKEND=redis requires REDIS_URL.")
        elif not (rate_limit_backend == "memory" and settings.ALLOW_IN_MEMORY_RATE_LIMIT):
            raise RuntimeError(
                "Production requires redis, or explicitly enabled in-memory rate limiting "
                "for a single-instance deployment."
            )

    # Supabase is authoritative when configured; only initialize the local
    # SQLite compatibility store for standalone development without Supabase.
    if not settings.SUPABASE_URL:
        init_db()
    yield
app=FastAPI(title="SmartSpend AI API",version="1.0.0",description="Secure personal finance management API",lifespan=lifespan)

# Optional provider error monitoring. PII collection is disabled by default.
if settings.SENTRY_DSN:
    try:
        import sentry_sdk
        from sentry_sdk.integrations.fastapi import FastApiIntegration
        from sentry_sdk.integrations.starlette import StarletteIntegration
        sentry_sdk.init(
            dsn=settings.SENTRY_DSN,
            integrations=[StarletteIntegration(), FastApiIntegration()],
            environment=settings.APP_ENV,
            send_default_pii=False,
            traces_sample_rate=0.1,
        )
    except ImportError:
        logging.getLogger(__name__).warning("SENTRY_DSN is set but sentry-sdk is not installed")

app.add_middleware(RequestLoggingMiddleware)


@app.middleware("http")
async def prevent_shared_caching_of_authenticated_responses(request, call_next):
    response = await call_next(request)
    if request.headers.get("authorization"):
        response.headers["Cache-Control"] = "private, no-store"
        response.headers["CDN-Cache-Control"] = "no-store"
        response.headers["Vary"] = "Authorization"
    return response
app.add_middleware(
    RateLimitMiddleware,
    requests=settings.RATE_LIMIT_REQUESTS,
    window_seconds=settings.RATE_LIMIT_WINDOW_SECONDS,
    redis_url=settings.REDIS_URL if settings.RATE_LIMIT_BACKEND.lower() == "redis" else "",
)

# FRONTEND_ORIGIN accepts one origin or a comma-separated allowlist. Local
# development origins are deliberately excluded in production.
configured_origins = [
    origin.strip().rstrip("/")
    for origin in settings.FRONTEND_ORIGIN.split(",")
    if origin.strip()
]
if settings.APP_ENV.lower() != "production":
    configured_origins.extend(["http://localhost:5173", "http://127.0.0.1:5173"])
# Capacitor Android WebView uses https://localhost (androidScheme=https).
# Allow the native shell to call the same API as the deployed web dashboard.
configured_origins.extend(["https://localhost", "capacitor://localhost"])
app.add_middleware(
    CORSMiddleware,
    allow_origins=sorted(set(configured_origins)),
    allow_credentials=True,
    allow_methods=["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept", "X-Requested-With"],
)
for router in [register_router,login_router,session_router,reset_router,oauth_router,profile_router,accounts_router,categories_router,transactions_router,reports_router,financial_modules_router,phase6_router,ai_router,financial_ai_router,assistant_router,phase11_router,phase12_router,people_settlements_router,drafts_router]:app.include_router(router)
@app.get("/health", tags=["operations"])
def health():
    """Liveness probe: confirms the API process is responding."""
    return {"status": "healthy", "version": "1.0.0"}


@app.get("/health/ready", tags=["operations"])
async def readiness():
    """Readiness probe checks required runtime dependencies without leaking secrets."""
    rate_limit_store = "not_configured"
    if settings.APP_ENV.lower() == "production" and settings.RATE_LIMIT_BACKEND.lower() == "redis":
        try:
            from redis.asyncio import Redis
            client = Redis.from_url(
                settings.REDIS_URL, socket_connect_timeout=0.75,
                socket_timeout=0.75, retry_on_timeout=False,
            )
            try:
                await client.ping()
                rate_limit_store = "connected"
            finally:
                await client.aclose()
        except Exception:
            # The middleware has a bounded local rate-limit fallback. Keep the
            # API ready during a Redis outage instead of triggering restarts.
            rate_limit_store = "degraded_local_fallback"
    return {
        "status": "ready",
        "version": "1.0.0",
        "environment": settings.APP_ENV,
        "supabase_configured": bool(settings.SUPABASE_URL and settings.SUPABASE_ANON_KEY),
        "rate_limit_store": rate_limit_store,
    }
@app.head("/health/ready", tags=["operations"])
async def readiness_head():
    """HEAD-compatible readiness probe for uptime monitors."""
    result = await readiness()
    if isinstance(result, JSONResponse):
        return Response(status_code=result.status_code)
    return Response(status_code=200)
@app.get("/")
def root():return {"message":"SmartSpend AI API","docs":"/docs"}
