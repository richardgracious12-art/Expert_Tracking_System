"""Bounded account + network login throttling, with a shared Redis production store."""
from collections import OrderedDict
from dataclasses import dataclass
import hashlib
import hmac
import time
from functools import lru_cache
from threading import Lock


@dataclass
class _State:
    failures: int
    blocked_until: float
    last_seen: float


class LoginThrottle:
    """Process-local fake-clock-friendly fallback for development and unit tests."""
    def __init__(self, *, account_limit=5, network_limit=20, window_seconds=900,
                 base_cooldown_seconds=2, max_cooldown_seconds=300, max_entries=10000,
                 clock=time.monotonic):
        self.account_limit = max(1, account_limit)
        self.network_limit = max(1, network_limit)
        self.window_seconds = max(1, window_seconds)
        self.base_cooldown_seconds = max(1, base_cooldown_seconds)
        self.max_cooldown_seconds = max(self.base_cooldown_seconds, max_cooldown_seconds)
        self.max_entries = max(100, max_entries)
        self.clock = clock
        self._states = OrderedDict()
        self._lock = Lock()

    def _prune(self, now):
        expired = [key for key, state in self._states.items()
                   if now - state.last_seen > self.window_seconds and state.blocked_until <= now]
        for key in expired:
            self._states.pop(key, None)
        while len(self._states) > self.max_entries:
            self._states.popitem(last=False)

    def check(self, account, network):
        now = self.clock()
        with self._lock:
            self._prune(now)
            retry = 0
            for key in (("account", account), ("network", network)):
                state = self._states.get(key)
                if state:
                    self._states.move_to_end(key)
                    retry = max(retry, int(state.blocked_until - now + 0.999))
            return max(0, retry)

    def failure(self, account, network):
        now = self.clock()
        with self._lock:
            self._prune(now)
            for key, limit in ((("account", account), self.account_limit),
                               (("network", network), self.network_limit)):
                state = self._states.get(key)
                if state is None or now - state.last_seen > self.window_seconds:
                    state = _State(0, 0, now)
                state.failures += 1
                state.last_seen = now
                if state.failures >= limit:
                    exponent = state.failures - limit
                    cooldown = min(self.max_cooldown_seconds,
                                   self.base_cooldown_seconds * (2 ** min(exponent, 20)))
                    state.blocked_until = max(state.blocked_until, now + cooldown)
                self._states[key] = state
                self._states.move_to_end(key)
            self._prune(now)

    def success(self, account, network):
        # Do not clear network-wide abuse just because one account authenticated.
        with self._lock:
            self._states.pop(("account", account), None)


class RedisLoginThrottle:
    """Atomic shared limiter for multiple API workers and instances.

    Identifiers are HMACed before being used as Redis keys, so email addresses
    and raw IPs are not stored in Redis key names.
    """
    _CHECK_LUA = """
    local now = redis.call('TIME')
    local now_ms = tonumber(now[1]) * 1000 + math.floor(tonumber(now[2]) / 1000)
    local retry = 0
    for i = 1, #KEYS do
      local blocked = tonumber(redis.call('HGET', KEYS[i], 'blocked_until') or '0')
      if blocked > now_ms then
        retry = math.max(retry, math.ceil((blocked - now_ms) / 1000))
      end
    end
    return retry
    """
    _FAILURE_LUA = """
    local now = redis.call('TIME')
    local now_ms = tonumber(now[1]) * 1000 + math.floor(tonumber(now[2]) / 1000)
    local window = tonumber(ARGV[1])
    local base = tonumber(ARGV[2])
    local maximum = tonumber(ARGV[3])
    local retry = 0
    for i = 1, 2 do
      local failures = redis.call('HINCRBY', KEYS[i], 'failures', 1)
      local limit = tonumber(ARGV[i + 3])
      local cooldown = 0
      if failures >= limit then
        local exponent = math.min(failures - limit, 20)
        cooldown = math.min(maximum, base * (2 ^ exponent))
      end
      if cooldown > 0 then
        local proposed = now_ms + cooldown * 1000
        local previous = tonumber(redis.call('HGET', KEYS[i], 'blocked_until') or '0')
        if previous > proposed then proposed = previous end
        redis.call('HSET', KEYS[i], 'blocked_until', proposed)
        retry = math.max(retry, math.ceil((proposed - now_ms) / 1000))
      end
      redis.call('EXPIRE', KEYS[i], window)
    end
    return retry
    """

    def __init__(self, redis_url, secret_key, *, account_limit=5, network_limit=20,
                 window_seconds=900, base_cooldown_seconds=2,
                 max_cooldown_seconds=300, key_prefix="smartspend:auth:login"):
        from redis import Redis
        self.client = Redis.from_url(redis_url, decode_responses=True,
                                     socket_connect_timeout=2, socket_timeout=2,
                                     health_check_interval=30)
        self.secret_key = secret_key.encode("utf-8")
        self.account_limit = max(1, account_limit)
        self.network_limit = max(1, network_limit)
        self.window_seconds = max(1, window_seconds)
        self.base_cooldown_seconds = max(1, base_cooldown_seconds)
        self.max_cooldown_seconds = max(self.base_cooldown_seconds, max_cooldown_seconds)
        self.key_prefix = key_prefix

    def _key(self, kind, value):
        digest = hmac.new(self.secret_key, f"{kind}:{value}".encode("utf-8"),
                          hashlib.sha256).hexdigest()
        return f"{self.key_prefix}:{kind}:{digest}"

    def check(self, account, network):
        result = self.client.eval(self._CHECK_LUA, 2,
                                  self._key("account", account),
                                  self._key("network", network))
        return max(0, int(result))

    def failure(self, account, network):
        result = self.client.eval(
            self._FAILURE_LUA, 2,
            self._key("account", account), self._key("network", network),
            self.window_seconds, self.base_cooldown_seconds,
            self.max_cooldown_seconds, self.account_limit, self.network_limit,
        )
        return max(0, int(result))

    def success(self, account, network):
        # Account-specific recovery only; keep network abuse history intact.
        self.client.delete(self._key("account", account))

    def close(self):
        self.client.close()


login_throttle = LoginThrottle()


@lru_cache(maxsize=4)
def get_login_throttle(redis_url, secret_key, **limits):
    if redis_url:
        return RedisLoginThrottle(redis_url, secret_key, **limits)
    return login_throttle
