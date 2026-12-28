from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from fastapi.testclient import TestClient
import pytest


def _response(status, payload):
    import json
    content = json.dumps(payload).encode()
    return SimpleNamespace(status_code=status, content=content, json=lambda: payload)


def test_money_conversion_is_exact():
    from app.integrations.supabase import money_to_minor, minor_to_money
    assert money_to_minor(Decimal("123.45")) == 12345
    assert minor_to_money(12345) == Decimal("123.45")


def test_protected_routes_reject_missing_or_invalid_supabase_token(monkeypatch):
    from app.core.config import settings
    from app.main import app
    monkeypatch.setattr(settings, "SUPABASE_URL", "https://unit-test.supabase.co")
    monkeypatch.setattr(settings, "SUPABASE_ANON_KEY", "sb_publishable_test")
    monkeypatch.setattr("httpx.get", lambda *a, **k: _response(401, {"message": "invalid"}))
    with TestClient(app) as client:
        # FastAPI HTTPBearer returns 403 when Authorization is absent,
        # and 401 when the token is present but invalid.
        assert client.get("/accounts/").status_code in (401, 403)
        assert client.get("/categories/").status_code in (401, 403)
        assert client.get("/transactions/").status_code in (401, 403)
        bad = {"Authorization": "Bearer invalid-token"}
        assert client.get("/accounts/", headers=bad).status_code == 401
        assert client.get("/transactions/", headers=bad).status_code == 401


def test_accounts_use_verified_user_jwt_for_postgrest(monkeypatch):
    from app.core.config import settings
    from app.main import app
    user_id = "11111111-1111-4111-8111-111111111111"
    token = "supabase-user-access-token"
    monkeypatch.setattr(settings, "SUPABASE_URL", "https://unit-test.supabase.co")
    monkeypatch.setattr(settings, "SUPABASE_ANON_KEY", "sb_publishable_test")
    monkeypatch.setattr("httpx.get", lambda *a, **k: _response(200, {"id": user_id, "email": "user@example.com"}))
    calls = []
    def fake_request(method, url, headers=None, params=None, json=None, timeout=None):
        calls.append((method, url, headers, params, json))
        if method == "POST":
            return _response(201, [{"id": "22222222-2222-4222-8222-222222222222", "user_id": user_id, "name": "Wallet", "type": "cash", "currency": "INR", "balance_minor": 12500, "is_archived": False}])
        if url.endswith("/accounts"):
            return _response(200, [{"id": "22222222-2222-4222-8222-222222222222", "user_id": user_id, "name": "Wallet", "type": "cash", "currency": "INR", "balance_minor": 12500, "is_archived": False}])
        return _response(200, [])
    monkeypatch.setattr("httpx.request", fake_request)
    with TestClient(app) as client:
        response = client.post("/accounts/", headers={"Authorization": f"Bearer {token}"}, json={"name": "Wallet", "account_type": "cash", "currency": "INR", "opening_balance": "125.00"})
    assert response.status_code == 201, response.text
    assert response.json()["opening_balance"] == Decimal("125.00")
    assert calls and all(call[2]["Authorization"] == f"Bearer {token}" for call in calls)
    assert calls[0][4]["user_id"] == user_id


def test_financial_module_routes_are_registered():
    from app.main import app
    # Use the public OpenAPI schema instead of inspecting FastAPI's internal
    # route objects, whose structure changed in newer FastAPI releases.
    paths = set(app.openapi()["paths"])
    expected = {
        "/budgets", "/budgets/{item_id}", "/goals", "/goals/{item_id}/contributions",
        "/recurring-payments", "/receipts", "/notifications", "/notifications/read-all",
    }
    assert expected <= paths


def test_financial_module_input_validation():
    from app.financial_modules import BudgetIn, GoalIn, RecurringIn, ReceiptIn
    from pydantic import ValidationError
    with pytest.raises(ValidationError):
        BudgetIn(amount="0", start_date="2026-01-01")
    with pytest.raises(ValidationError):
        GoalIn(title="Trip", target_amount="100", current_amount="101")
    with pytest.raises(ValidationError):
        RecurringIn(merchant="Rent", amount="10", frequency="monthly", start_date="2026-01-01", next_expected_date="2026-02-01")
    with pytest.raises(ValidationError):
        ReceiptIn(file_path="x", file_size=11 * 1024 * 1024, mime_type="image/jpeg")
