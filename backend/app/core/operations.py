"""Operational middleware: shared Redis limiter (production) and local fallback."""
from __future__ import annotations

import logging
import time
import uuid
from collections import defaultdict, deque
from typing import Optional

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

logger = logging.getLogger("smartspend.operations")


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Sliding-window limiter. Redis mode is atomic and shared across workers.

    In-memory mode is intended for local development/single-process testing only.
    Redis failures fail closed with 503 so a production deployment does not
    silently lose abuse protection during a store outage.
    """
    _LUA = """
    local key = KEYS[1]
    local now = tonumber(ARGV[1])
    local window = tonumber(ARGV[2])
    local limit = tonumber(ARGV[3])
    local member = ARGV[4]
    redis.call('ZREMRANGEBYSCORE', key, '-inf', now - window)
    local count = redis.call('ZCARD', key)
    if count >= limit then
      local first = redis.call('ZRANGE', key, 0, 0, 'WITHSCORES')
      local retry = window
    if first[2] then retry = math.max(1, window - (now - tonumber(first[2]))) end
    return {0, math.ceil(retry / 1000)}
    end
    redis.call('ZADD', key, now, member)
    redis.call('PEXPIRE', key, window * 1000)
    return {1, 0}
    """

    def __init__(self, app, requests: int = 120, window_seconds: int = 60,
                 exempt_paths=("/health", "/health/ready"), redis_url: str = "",
                 key_prefix: str = "smartspend:ratelimit"):
        super().__init__(app)
        self.requests = max(1, int(requests))
        self.window_seconds = max(1, int(window_seconds))
        self.exempt_paths = set(exempt_paths)
        self.redis_url = redis_url.strip()
        self.key_prefix = key_prefix
        self.hits = defaultdict(deque)
        self._redis = None

    async def _redis_allowed(self, client: str) -> tuple[bool, int]:
        if self._redis is None:
            from redis.asyncio import Redis
            self._redis = Redis.from_url(self.redis_url, decode_responses=True,
                                         socket_connect_timeout=2, socket_timeout=2)
        now_ms = int(time.time() * 1000)
        result = await self._redis.eval(
            self._LUA, 1, f"{self.key_prefix}:{client}", now_ms,
            self.window_seconds * 1000, self.requests, str(uuid.uuid4()),
        )
        return bool(int(result[0])), int(result[1])

    async def dispatch(self, request: Request, call_next):
        if request.url.path in self.exempt_paths or request.method == "OPTIONS":
            return await call_next(request)
        client = request.client.host if request.client else "unknown"
        if self.redis_url:
            try:
                allowed, retry_after = await self._redis_allowed(client)
            except Exception:
                logger.exception("rate_limit_store_unavailable")
                return JSONResponse(status_code=503,
                    content={"detail": "Request protection is temporarily unavailable."},
                    headers={"Retry-After": "5"})
            if not allowed:
                return JSONResponse(status_code=429,
                    content={"detail": "Rate limit exceeded. Please try again later."},
                    headers={"Retry-After": str(max(1, retry_after))})
        else:
            now = time.monotonic()
            bucket = self.hits[client]
            cutoff = now - self.window_seconds
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= self.requests:
                retry_after = max(1, int(self.window_seconds - (now - bucket[0])))
                return JSONResponse(status_code=429,
                    content={"detail": "Rate limit exceeded. Please try again later."},
                    headers={"Retry-After": str(retry_after)})
            bucket.append(now)
        return await call_next(request)


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Log operational metadata only; never log query strings, bodies or headers."""
    async def dispatch(self, request: Request, call_next):
        supplied_id = request.headers.get("X-Request-ID", "")
        request_id = supplied_id if supplied_id and len(supplied_id) <= 80 and all(
            ch.isalnum() or ch in "-_." for ch in supplied_id
        ) else str(uuid.uuid4())
        started = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            logger.exception("request_failed", extra={
                "request_id": request_id, "method": request.method,
                "path": request.url.path,
            })
            raise
        elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
        response.headers["X-Request-ID"] = request_id
        logger.info("request_complete", extra={
            "request_id": request_id, "method": request.method,
            "path": request.url.path, "status_code": response.status_code,
            "duration_ms": elapsed_ms,
        })
        return response
