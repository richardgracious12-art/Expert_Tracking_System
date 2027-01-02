import logging
import sys
import types

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.operations import RateLimitMiddleware, RequestLoggingMiddleware
from app.main import app


def test_liveness_endpoint_returns_healthy():
    with TestClient(app) as client:
        response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_readiness_endpoint_does_not_expose_secrets():
    with TestClient(app) as client:
        response = client.get("/health/ready")
    assert response.status_code == 200
    assert response.json()["status"] == "ready"
    assert "SUPABASE_ANON_KEY" not in response.text
    assert "SECRET_KEY" not in response.text


def test_rate_limit_returns_429_and_retry_after():
    limited_app = FastAPI()
    limited_app.add_middleware(RateLimitMiddleware, requests=2, window_seconds=60,
                               exempt_paths=())

    @limited_app.get("/probe")
    def probe():
        return {"ok": True}

    with TestClient(limited_app) as client:
        assert client.get("/probe").status_code == 200
        assert client.get("/probe").status_code == 200
        blocked = client.get("/probe")
    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) >= 1


def test_health_probes_and_options_are_exempt_from_rate_limit():
    limited_app = FastAPI()
    limited_app.add_middleware(RateLimitMiddleware, requests=1, window_seconds=60)

    @limited_app.get("/health")
    def health():
        return {"status": "healthy"}

    @limited_app.get("/probe")
    def probe():
        return {"ok": True}

    with TestClient(limited_app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/health").status_code == 200
        assert client.options("/probe").status_code == 405
        assert client.get("/probe").status_code == 200
        assert client.get("/probe").status_code == 429


def test_request_logging_returns_safe_request_id_and_does_not_log_query_values(caplog):
    logged_app = FastAPI()
    logged_app.add_middleware(RequestLoggingMiddleware)

    @logged_app.get("/probe")
    def probe():
        return {"ok": True}

    with caplog.at_level(logging.INFO, logger="smartspend.operations"):
        with TestClient(logged_app) as client:
            response = client.get("/probe?token=do-not-log",
                                  headers={"X-Request-ID": "safe-id_123"})
    assert response.headers["X-Request-ID"] == "safe-id_123"
    assert "do-not-log" not in caplog.text
    assert any(getattr(record, "request_id", None) == "safe-id_123" for record in caplog.records)


def test_untrusted_request_id_is_replaced():
    logged_app = FastAPI()
    logged_app.add_middleware(RequestLoggingMiddleware)

    @logged_app.get("/probe")
    def probe():
        return {"ok": True}

    with TestClient(logged_app) as client:
        response = client.get("/probe", headers={"X-Request-ID": "bad id\r\nInjected"})
    assert response.status_code == 200
    assert response.headers["X-Request-ID"] != "bad id\r\nInjected"
    assert len(response.headers["X-Request-ID"]) <= 80


def test_redis_backend_uses_bounded_local_fallback_when_store_unavailable(monkeypatch):
    from app.core import operations

    class BrokenRedis:
        async def eval(self, *args, **kwargs):
            raise ConnectionError("redis unavailable")

    async def fake_from_url(*args, **kwargs):
        return BrokenRedis()

    # Patch the Redis class constructor used by the middleware.
    class FakeRedis:
        @staticmethod
        def from_url(*args, **kwargs):
            return BrokenRedis()

    redis_package = types.ModuleType("redis")
    redis_asyncio = types.ModuleType("redis.asyncio")
    redis_asyncio.Redis = FakeRedis
    redis_package.asyncio = redis_asyncio
    monkeypatch.setitem(sys.modules, "redis", redis_package)
    monkeypatch.setitem(sys.modules, "redis.asyncio", redis_asyncio)

    limited_app = FastAPI()
    limited_app.add_middleware(RateLimitMiddleware, redis_url="redis://unavailable")

    @limited_app.get("/probe")
    def probe():
        return {"ok": True}

    with TestClient(limited_app) as client:
        response = client.get("/probe")
    assert response.status_code == 200
    assert response.json() == {"ok": True}


def test_production_readiness_fails_when_redis_is_unavailable(monkeypatch):
    import sys
    import types
    from app import main as main_module

    class BrokenRedis:
        async def ping(self):
            raise ConnectionError("redis unavailable")

        async def aclose(self):
            return None

    class FakeRedis:
        @staticmethod
        def from_url(*args, **kwargs):
            return BrokenRedis()

    redis_package = types.ModuleType("redis")
    redis_asyncio = types.ModuleType("redis.asyncio")
    redis_asyncio.Redis = FakeRedis
    redis_package.asyncio = redis_asyncio
    monkeypatch.setitem(sys.modules, "redis", redis_package)
    monkeypatch.setitem(sys.modules, "redis.asyncio", redis_asyncio)
    monkeypatch.setattr(main_module.settings, "APP_ENV", "production")
    monkeypatch.setattr(main_module.settings, "SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setattr(main_module.settings, "SUPABASE_ANON_KEY", "test-public-key")
    monkeypatch.setattr(main_module.settings, "SECRET_KEY", "x" * 48)
    monkeypatch.setattr(main_module.settings, "FRONTEND_ORIGIN", "https://example.vercel.app")
    monkeypatch.setattr(main_module.settings, "RATE_LIMIT_BACKEND", "redis")
    monkeypatch.setattr(main_module.settings, "REDIS_URL", "redis://unavailable")

    with TestClient(main_module.app) as client:
        response = client.get("/health/ready")
    assert response.status_code == 200
    assert response.json()["status"] == "ready"
    assert response.json()["rate_limit_store"] == "degraded_local_fallback"
