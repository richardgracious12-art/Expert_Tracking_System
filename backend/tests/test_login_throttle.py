from app.auth.throttle import LoginThrottle


class FakeClock:
    def __init__(self):
        self.now = 100.0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


def test_account_throttle_cools_down_and_legitimate_login_recovers():
    clock = FakeClock()
    limiter = LoginThrottle(account_limit=2, network_limit=10,
                            base_cooldown_seconds=5, max_cooldown_seconds=20,
                            clock=clock)
    assert limiter.check("owner@example.com", "203.0.113.10") == 0
    limiter.failure("owner@example.com", "203.0.113.10")
    assert limiter.check("owner@example.com", "203.0.113.10") == 0
    limiter.failure("owner@example.com", "203.0.113.10")
    assert limiter.check("owner@example.com", "203.0.113.10") == 5
    clock.advance(5)
    assert limiter.check("owner@example.com", "203.0.113.10") == 0
    # A legitimate successful login clears the account and network failure state.
    limiter.success("owner@example.com", "203.0.113.10")
    assert limiter.check("owner@example.com", "203.0.113.10") == 0
    limiter.failure("owner@example.com", "203.0.113.10")
    assert limiter.check("owner@example.com", "203.0.113.10") == 0


def test_network_limit_applies_across_distinct_accounts_and_cooldown_is_bounded():
    clock = FakeClock()
    limiter = LoginThrottle(account_limit=10, network_limit=2,
                            base_cooldown_seconds=3, max_cooldown_seconds=6,
                            clock=clock)
    limiter.failure("one@example.com", "203.0.113.20")
    assert limiter.check("two@example.com", "203.0.113.20") == 0
    limiter.failure("two@example.com", "203.0.113.20")
    assert limiter.check("three@example.com", "203.0.113.20") == 3
    clock.advance(3)
    limiter.failure("three@example.com", "203.0.113.20")
    assert limiter.check("four@example.com", "203.0.113.20") == 6
    clock.advance(6)
    assert limiter.check("four@example.com", "203.0.113.20") == 0


def test_supabase_password_login_is_proxied_and_throttle_is_applied(client, monkeypatch):
    from types import SimpleNamespace
    from app.auth import login as login_module
    from app.core.config import settings

    class StubThrottle:
        def __init__(self):
            self.failures = []
            self.successes = []
            self.retry = 0

        def check(self, account, network):
            return self.retry

        def failure(self, account, network):
            self.failures.append((account, network))

        def success(self, account, network):
            self.successes.append((account, network))

    limiter = StubThrottle()
    monkeypatch.setattr(settings, "SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setattr(settings, "SUPABASE_ANON_KEY", "test-publishable-key")
    monkeypatch.setattr(settings, "REDIS_URL", "redis://redis.example")
    monkeypatch.setattr(settings, "SECRET_KEY", "test-secret-key-that-is-long-enough-123")
    monkeypatch.setattr(login_module, "get_login_throttle", lambda *args, **kwargs: limiter)

    calls = []
    def invalid_auth(url, **kwargs):
        calls.append((url, kwargs))
        return SimpleNamespace(status_code=400, headers={},
                               json=lambda: {"code": "invalid_credentials"})
    monkeypatch.setattr(login_module.httpx, "post", invalid_auth)

    denied = client.post("/auth/supabase/login",
                         json={"email": "OWNER@example.com", "password": "wrong-password"})
    assert denied.status_code == 401
    assert denied.json()["detail"] == "Invalid email or password"
    assert limiter.failures and limiter.failures[0][0] == "owner@example.com"
    assert calls[0][0] == "https://example.supabase.co/auth/v1/token"
    assert calls[0][1]["params"] == {"grant_type": "password"}

    limiter.retry = 17
    blocked = client.post("/auth/supabase/login",
                          json={"email": "owner@example.com", "password": "anything"})
    assert blocked.status_code == 429
    assert blocked.headers["retry-after"] == "17"
    assert len(calls) == 1  # Supabase is not contacted during cooldown.


def test_supabase_password_login_persists_session_and_resets_account_state(client, monkeypatch):
    from types import SimpleNamespace
    from app.auth import login as login_module
    from app.core.config import settings

    class StubThrottle:
        def __init__(self):
            self.successes = []

        def check(self, account, network):
            return 0

        def failure(self, account, network):
            raise AssertionError("A successful login must not count as a failure")

        def success(self, account, network):
            self.successes.append(account)

    limiter = StubThrottle()
    monkeypatch.setattr(settings, "SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setattr(settings, "SUPABASE_ANON_KEY", "test-publishable-key")
    monkeypatch.setattr(settings, "REDIS_URL", "redis://redis.example")
    monkeypatch.setattr(settings, "SECRET_KEY", "test-secret-key-that-is-long-enough-123")
    monkeypatch.setattr(login_module, "get_login_throttle", lambda *args, **kwargs: limiter)
    monkeypatch.setattr(login_module.httpx, "post", lambda *args, **kwargs: SimpleNamespace(
        status_code=200, headers={}, json=lambda: {
            "access_token": "access-token",
            "refresh_token": "refresh-token",
            "expires_in": 3600,
            "token_type": "bearer",
            "user": {"id": "user-123", "email": "owner@example.com"},
        }
    ))

    response = client.post("/auth/supabase/login",
                           json={"email": "owner@example.com", "password": "correct-password"})
    assert response.status_code == 200
    assert response.json()["access_token"] == "access-token"
    assert response.json()["refresh_token"] == "refresh-token"
    assert "user" not in response.json()  # The browser SDK resolves user data from the session.
    assert limiter.successes == ["owner@example.com"]


def test_redis_throttle_uses_atomic_shared_keys_and_hides_identifiers(monkeypatch):
    import redis
    from app.auth.throttle import RedisLoginThrottle

    class FakeRedis:
        def __init__(self):
            self.calls = []
            self.deleted = []

        def eval(self, script, numkeys, *args):
            self.calls.append((script, numkeys, args))
            return 4 if "HINCRBY" in script else 0

        def delete(self, key):
            self.deleted.append(key)

        def close(self):
            pass

    fake = FakeRedis()
    monkeypatch.setattr(redis.Redis, "from_url", lambda *args, **kwargs: fake)
    limiter = RedisLoginThrottle(
        "redis://redis.example",
        "test-hmac-secret",
        account_limit=5,
        network_limit=20,
    )

    assert limiter.check("private@example.com", "203.0.113.55") == 0
    assert limiter.failure("private@example.com", "203.0.113.55") == 4
    limiter.success("private@example.com", "203.0.113.55")

    check_call, failure_call = fake.calls
    assert check_call[1] == 2 and failure_call[1] == 2
    assert "HINCRBY" in failure_call[0]
    account_key, network_key = failure_call[2][:2]
    assert account_key.startswith("smartspend:auth:login:account:")
    assert network_key.startswith("smartspend:auth:login:network:")
    assert "private@example.com" not in account_key
    assert "203.0.113.55" not in network_key
    assert fake.deleted == [account_key]
