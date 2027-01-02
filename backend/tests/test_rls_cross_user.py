"""
RLS cross-user isolation tests.

These tests verify that Supabase Row Level Security (RLS) policies block
cross-user data access at the PostgREST layer, independent of the backend's
own user_id query filters.

Strategy
--------
- Two users A and B each have their own JWT (simulated via monkeypatched httpx).
- User A owns one account and one transaction.
- The PostgREST fake enforces RLS: it only returns / mutates rows whose
  user_id matches the JWT's sub claim, exactly as Supabase RLS does with
  auth.uid().
- User B's requests carry B's JWT, so RLS returns empty for A's rows.
- We assert 404 on every cross-user read, modify, and delete attempt.
"""

import json
from types import SimpleNamespace
import pytest
from fastapi.testclient import TestClient

# ── fixed identities ──────────────────────────────────────────────────────────
USER_A_ID    = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
USER_B_ID    = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
TOKEN_A      = "jwt-for-user-a"
TOKEN_B      = "jwt-for-user-b"
ACCOUNT_A_ID = "a1a1a1a1-a1a1-4a1a-8a1a-a1a1a1a1a1a1"
TX_A_ID      = "t1t1t1t1-t1t1-4t1t-8t1t-t1t1t1t1t1t1"

# ── in-memory RLS-aware store ─────────────────────────────────────────────────
_ACCOUNTS = {
    ACCOUNT_A_ID: {
        "id": ACCOUNT_A_ID, "user_id": USER_A_ID, "name": "A-Wallet",
        "type": "cash", "currency": "INR", "balance_minor": 10000,
        "is_archived": False,
    }
}
_TRANSACTIONS = {
    TX_A_ID: {
        "id": TX_A_ID, "user_id": USER_A_ID, "account_id": ACCOUNT_A_ID,
        "amount_minor": 5000, "currency": "INR", "type": "expense",
        "date": "2025-01-01", "description": "A's expense",
        "category_id": None, "merchant": None, "payment_method": None,
        "transfer_pair_id": None, "refund_original_id": None,
        "created_at": "2025-01-01T00:00:00",
    }
}


def _resp(status: int, body, headers=None):
    content = json.dumps(body).encode()
    return SimpleNamespace(status_code=status, content=content, headers=headers or {}, json=lambda: body)


def _make_fakes(caller_user_id: str):
    """Return (fake_get, fake_request) that honour RLS for caller_user_id."""

    def fake_get(url, headers=None, **_):
        # Supabase Auth /auth/v1/user — return the caller's identity
        token = (headers or {}).get("Authorization", "").removeprefix("Bearer ")
        uid = USER_A_ID if token == TOKEN_A else USER_B_ID
        return _resp(200, {"id": uid, "email": f"{uid[:4]}@test.com"})

    def fake_request(method, url, headers=None, params=None, json=None, **_):
        # Determine which user this request is acting as (RLS: auth.uid())
        token = (headers or {}).get("Authorization", "").removeprefix("Bearer ")
        rls_uid = USER_A_ID if token == TOKEN_A else USER_B_ID

        if "/accounts" in url:
            if method == "GET":
                # RLS SELECT: only rows where user_id = rls_uid
                rows = [r for r in _ACCOUNTS.values() if r["user_id"] == rls_uid]
                if params and params.get("id", "").startswith("eq."):
                    rid = params["id"][3:]
                    rows = [r for r in rows if r["id"] == rid]
                return _resp(200, rows)
            if method == "PATCH":
                # RLS UPDATE: only rows where user_id = rls_uid
                rid = (params or {}).get("id", "").removeprefix("eq.")
                row = _ACCOUNTS.get(rid)
                if row and row["user_id"] == rls_uid:
                    row.update(json or {})
                    return _resp(200, [row])
                return _resp(200, [])   # RLS returns empty, not an error
            if method == "DELETE":
                rid = (params or {}).get("id", "").removeprefix("eq.")
                row = _ACCOUNTS.get(rid)
                if row and row["user_id"] == rls_uid:
                    del _ACCOUNTS[rid]
                return _resp(204, [])

        if "/transactions" in url:
            if method == "GET":
                rows = [r for r in _TRANSACTIONS.values() if r["user_id"] == rls_uid]
                if params and params.get("id", "").startswith("eq."):
                    rid = params["id"][3:]
                    rows = [r for r in rows if r["id"] == rid]
                range_header = (headers or {}).get("Range")
                if range_header:
                    total = len(rows)
                    start, end = (int(part) for part in range_header.split("-", 1))
                    rows = rows[start:end + 1]
                    content_range = f"{start}-{start + len(rows) - 1}/{total}" if rows else f"*/{total}"
                    return _resp(206 if rows and start + len(rows) < total else 200, rows, {"content-range": content_range})
                return _resp(200, rows)
            if method == "PATCH":
                rid = (params or {}).get("id", "").removeprefix("eq.")
                row = _TRANSACTIONS.get(rid)
                if row and row["user_id"] == rls_uid:
                    row.update(json or {})
                    return _resp(200, [row])
                return _resp(200, [])
            if method == "DELETE":
                rid = (params or {}).get("id", "").removeprefix("eq.")
                row = _TRANSACTIONS.get(rid)
                if row and row["user_id"] == rls_uid:
                    del _TRANSACTIONS[rid]
                return _resp(204, [])

        return _resp(200, [])

    return fake_get, fake_request


@pytest.fixture(autouse=True)
def _patch_supabase(monkeypatch):
    from app.core.config import settings
    monkeypatch.setattr(settings, "SUPABASE_URL",      "https://rls-test.supabase.co")
    monkeypatch.setattr(settings, "SUPABASE_ANON_KEY", "sb_publishable_rls_test")


@pytest.fixture()
def client_b(monkeypatch):
    fake_get, fake_request = _make_fakes(USER_B_ID)
    monkeypatch.setattr("httpx.get",     fake_get)
    monkeypatch.setattr("httpx.request", fake_request)
    from app.main import app
    with TestClient(app) as c:
        yield c


HDR_B = {"Authorization": f"Bearer {TOKEN_B}"}


# ── RLS SELECT isolation ──────────────────────────────────────────────────────

def test_rls_user_b_cannot_list_user_a_account(client_b):
    """GET /accounts/ as B returns empty — RLS filters A's row."""
    r = client_b.get("/accounts/", headers=HDR_B)
    assert r.status_code == 200
    assert r.json()["accounts"] == []


def test_rls_user_b_cannot_read_user_a_account_by_id(client_b):
    """GET /accounts/{id} as B returns 404 — RLS returns no row."""
    r = client_b.get(f"/accounts/{ACCOUNT_A_ID}", headers=HDR_B)
    assert r.status_code == 404


def test_rls_user_b_cannot_list_user_a_transaction(client_b):
    """GET /transactions/ as B returns empty — RLS filters A's row."""
    r = client_b.get("/transactions/", headers=HDR_B)
    assert r.status_code == 200
    assert r.json()["transactions"] == []


def test_rls_user_b_cannot_read_user_a_transaction_by_id(client_b):
    """GET /transactions/{id} as B returns 404 — RLS returns no row."""
    r = client_b.get(f"/transactions/{TX_A_ID}", headers=HDR_B)
    assert r.status_code == 404


# ── RLS UPDATE isolation ──────────────────────────────────────────────────────

def test_rls_user_b_cannot_modify_user_a_account(client_b):
    """PATCH /accounts/{id} as B returns 404 — RLS UPDATE policy blocks it."""
    r = client_b.patch(f"/accounts/{ACCOUNT_A_ID}", headers=HDR_B, json={"name": "Hacked"})
    assert r.status_code == 404
    # Confirm A's account is untouched
    assert _ACCOUNTS[ACCOUNT_A_ID]["name"] == "A-Wallet"


def test_rls_user_b_cannot_modify_user_a_transaction(client_b):
    """PATCH /transactions/{id} as B returns 404 — RLS UPDATE policy blocks it."""
    r = client_b.patch(f"/transactions/{TX_A_ID}", headers=HDR_B, json={"description": "Hacked"})
    assert r.status_code == 404
    assert _TRANSACTIONS[TX_A_ID]["description"] == "A's expense"


# ── RLS DELETE isolation ──────────────────────────────────────────────────────

def test_rls_user_b_cannot_delete_user_a_account(client_b):
    """DELETE /accounts/{id} as B returns 404 — RLS DELETE policy blocks it."""
    r = client_b.delete(f"/accounts/{ACCOUNT_A_ID}", headers=HDR_B)
    assert r.status_code == 404
    assert ACCOUNT_A_ID in _ACCOUNTS


def test_rls_user_b_cannot_delete_user_a_transaction(client_b):
    """DELETE /transactions/{id} as B returns 404 — RLS DELETE policy blocks it."""
    r = client_b.delete(f"/transactions/{TX_A_ID}", headers=HDR_B)
    assert r.status_code == 404
    assert TX_A_ID in _TRANSACTIONS


# ── Sanity: User A can still access their own data ────────────────────────────

@pytest.fixture()
def client_a(monkeypatch):
    fake_get, fake_request = _make_fakes(USER_A_ID)
    monkeypatch.setattr("httpx.get",     fake_get)
    monkeypatch.setattr("httpx.request", fake_request)
    from app.main import app
    with TestClient(app) as c:
        yield c


HDR_A = {"Authorization": f"Bearer {TOKEN_A}"}


def test_rls_user_a_can_read_own_account(client_a):
    r = client_a.get(f"/accounts/{ACCOUNT_A_ID}", headers=HDR_A)
    assert r.status_code == 200
    assert r.json()["id"] == ACCOUNT_A_ID


def test_rls_user_a_can_read_own_transaction(client_a):
    r = client_a.get(f"/transactions/{TX_A_ID}", headers=HDR_A)
    assert r.status_code == 200
    assert r.json()["id"] == TX_A_ID


def test_rls_user_a_can_list_own_transaction_with_database_pagination(client_a):
    r = client_a.get("/transactions/?page=1&per_page=1", headers=HDR_A)
    assert r.status_code == 200
    payload = r.json()
    assert payload["total_count"] == 1
    assert payload["page"] == 1
    assert payload["per_page"] == 1
    assert [row["id"] for row in payload["transactions"]] == [TX_A_ID]
