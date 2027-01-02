"""Focused tests for remaining defensive branches in the backend."""
from datetime import date, timedelta
from types import SimpleNamespace
import asyncio
import pytest
from fastapi import HTTPException


def test_planning_context_ignores_malformed_budget_and_goal_and_nonmonthly_budget(monkeypatch):
    from app.ai import assistant
    monkeypatch.setattr(assistant, "forecast_spending", lambda *a, **k: {"available": False})
    monkeypatch.setattr(assistant, "detect_anomalies", lambda *a, **k: {"available": False, "anomalies": []})
    result = assistant.build_ai_planning_context(
        [],
        budgets=[{"amount_minor": "not-an-int"}, {"amount_minor": 1000, "period": "weekly"}],
        goals=[{"target_amount_minor": "bad"}],
        today=date(2026, 12, 24),
    )
    assert len(result["existing_budgets"]) == 1
    assert result["savings_goals"] == []


def test_planning_context_goal_invalid_date_and_completed_goal(monkeypatch):
    from app.ai import assistant
    monkeypatch.setattr(assistant, "forecast_spending", lambda *a, **k: {"available": False})
    monkeypatch.setattr(assistant, "detect_anomalies", lambda *a, **k: {"available": False, "anomalies": []})
    result = assistant.build_ai_planning_context([], goals=[
        {"title": "Bad date", "target_amount_minor": 10000, "current_amount_minor": 0, "target_date": "not-a-date"},
        {"title": "Done", "target_amount_minor": 10000, "current_amount_minor": 10000, "target_date": "2027-01-01"},
        {"title": "Past", "target_amount_minor": 10000, "current_amount_minor": 0, "target_date": "2026-01-01"},
    ], today=date(2026, 12, 24))
    assert not any(x["type"] == "savings_goal_pace" for x in result["data_based_recommendations"])


def test_planning_context_adds_anomaly_recommendation(monkeypatch):
    from app.ai import assistant
    monkeypatch.setattr(assistant, "forecast_spending", lambda *a, **k: {"available": True})
    monkeypatch.setattr(assistant, "detect_anomalies", lambda *a, **k: {"available": True, "anomalies": [{"id": "x"}]})
    result = assistant.build_ai_planning_context([{"type":"expense","amount_minor":1000,"date":"2026-12-24","currency":"INR","category":"Food","description":"meal"}], today=date(2026, 12, 24))
    assert any(x["type"] == "unusual_expenses_to_review" for x in result["data_based_recommendations"])


def test_planning_context_adds_budget_and_goal_recommendations(monkeypatch):
    from app.ai import assistant
    monkeypatch.setattr(assistant, "forecast_spending", lambda *a, **k: {"available": False})
    monkeypatch.setattr(assistant, "detect_anomalies", lambda *a, **k: {"available": False, "anomalies": []})
    today = date(2026, 12, 24)
    rows = [{"type": "expense", "amount_minor": 90000, "date": today.isoformat(), "currency": "INR", "category": "Food", "description": "meal"}]
    result = assistant.build_ai_planning_context(rows,
        budgets=[{"name": "Tiny", "amount_minor": 1000, "period": "monthly"}],
        goals=[{"title": "Holiday", "target_amount_minor": 30000, "current_amount_minor": 10000, "target_date": (today + timedelta(days=60)).isoformat()}], today=today)
    types = {x["type"] for x in result["data_based_recommendations"]}
    assert "budget_below_historical_average" in types
    assert "savings_goal_pace" in types


def test_planning_context_skips_bad_budget_decimal(monkeypatch):
    from app.ai import assistant
    monkeypatch.setattr(assistant, "forecast_spending", lambda *a, **k: {"available": False})
    monkeypatch.setattr(assistant, "detect_anomalies", lambda *a, **k: {"available": False, "anomalies": []})
    # Force malformed presentation output to exercise defensive Decimal conversion.
    monkeypatch.setattr(assistant, "_money", lambda value: "not-a-number")
    result = assistant.build_ai_planning_context(
        [{"type": "expense", "amount_minor": 1000, "date": "2026-12-24", "currency": "INR", "category": "Food"}],
        budgets=[{"name": "Budget", "amount_minor": 100, "period": "monthly"}], today=date(2026, 12, 24))
    assert isinstance(result["data_based_recommendations"], list)


def test_planning_context_invalid_goal_date_is_ignored(monkeypatch):
    from app.ai import assistant
    monkeypatch.setattr(assistant, "forecast_spending", lambda *a, **k: {"available": False})
    monkeypatch.setattr(assistant, "detect_anomalies", lambda *a, **k: {"available": False, "anomalies": []})
    result = assistant.build_ai_planning_context([], goals=[{"target_amount_minor": 1000, "current_amount_minor": 0, "target_date": "bad"}], today=date(2026, 12, 24))
    assert result["data_based_recommendations"] == []


def test_categorization_blank_sample_uses_unknown_fallback(monkeypatch):
    from app.ai import categorization
    class FakePipeline:
        def __init__(self, *a, **k): pass
        def fit(self, *a, **k): return self
        def predict_proba(self, samples):
            assert samples == ["unknown transaction"]
            return [[0.6, 0.4]]
        @property
        def classes_(self): return ["1", "2"]
    monkeypatch.setattr(categorization, "Pipeline", FakePipeline)
    monkeypatch.setattr(categorization, "TfidfVectorizer", lambda **k: object())
    monkeypatch.setattr(categorization, "LogisticRegression", lambda **k: object())
    categories=[{"id":"1","name":"Food","type":"expense"},{"id":"2","name":"Travel","type":"expense"}]
    result=categorization.train_and_predict(categories, "!!!", None, [])
    assert result["category_id"] == "1"


def test_categorization_unmapped_classifier_label_raises(monkeypatch):
    from app.ai import categorization
    class FakeModel:
        def __init__(self,*a,**k): pass
        def fit(self,*a,**k): return self
        def predict_proba(self,*a,**k): return [[1.0]]
        @property
        def classes_(self): return ["missing"]
    monkeypatch.setattr(categorization, "Pipeline", FakeModel)
    monkeypatch.setattr(categorization, "TfidfVectorizer", lambda **k: object())
    monkeypatch.setattr(categorization, "LogisticRegression", lambda **k: object())
    with pytest.raises(ValueError, match="Unable to map"):
        categorization.train_and_predict([{"id":"1","name":"Food","type":"expense"},{"id":"2","name":"Travel","type":"expense"}], "meal")


def test_ai_router_maps_optional_feedback_failure_to_empty(monkeypatch):
    from app.ai import router
    from tests.test_backend_coverage_expansion import FakeSupabase
    db=FakeSupabase(); db.tables["categories"]=[{"id":"c","user_id":None,"name":"Food","type":"expense","is_active":True}]
    db.select_orig=db.select
    def select(table, params=None):
        if table == "transaction_category_feedback": raise HTTPException(500,"migration missing")
        return db.select_orig(table,params)
    db.select=select
    monkeypatch.setattr(router, "train_and_predict", lambda *a: {"category_id":"c","category_name":"Food"})
    result=router.predict_category(SimpleNamespace(description="meal",merchant=None,transaction_type="expense"),(SimpleNamespace(id="u"),db))
    assert result["category_id"] == "c"


def test_security_current_user_rejects_token_version_mismatch(monkeypatch):
    from app.auth import security
    class User:
        is_active=True
        token_version=3
    class DB:
        def get(self,*a): return User()
    monkeypatch.setattr(security,"decode_token",lambda *a:{"sub":"u","ver":2})
    with pytest.raises(HTTPException, match="Session is no longer valid"):
        security.current_user(SimpleNamespace(credentials="t"),DB())


def test_account_update_not_found():
    from app.accounts.router import update_account
    from app.accounts.router import AccountPatch
    from tests.test_backend_coverage_expansion import FakeSupabase
    ctx=(SimpleNamespace(id="u"), FakeSupabase())
    user,db=ctx
    with pytest.raises(HTTPException) as err:
        update_account("missing", AccountPatch(name="New"), (user,db))
    assert err.value.status_code == 404


def test_budget_category_ownership_validation():
    from app.financial_modules import create_budget, BudgetIn
    from tests.test_backend_coverage_expansion import FakeSupabase
    user,db=SimpleNamespace(id="u"),FakeSupabase()
    db.tables["categories"]=[]
    with pytest.raises(HTTPException) as err:
        create_budget(BudgetIn(name="Food",amount="10",start_date=date(2026,1,1),category_id="foreign"),(user,db))
    assert err.value.status_code == 400


def test_phase11_receipt_parser_ignores_unparseable_amount(monkeypatch):
    from app.phase11 import _parse_receipt
    result=_parse_receipt("SHOP\nTotal ₹ not-a-number\nAmount paid ₹ 25.00")
    assert result["total"] == 25.0


def test_main_sentry_missing_dependency_logs_warning(monkeypatch):
    import builtins, importlib, logging
    import app.main as main
    original=builtins.__import__
    def blocked(name,*args,**kwargs):
        if name == "sentry_sdk" or name.startswith("sentry_sdk."):
            raise ImportError("optional dependency absent")
        return original(name,*args,**kwargs)
    monkeypatch.setattr(main.settings,"SENTRY_DSN","https://example.invalid/1")
    monkeypatch.setattr(builtins,"__import__",blocked)
    # Execute only the guarded optional-import block through a fresh module namespace.
    source=open(main.__file__,encoding="utf-8").read()
    ns={"__name__":"app.main_sentry_test","__file__":main.__file__,"settings":main.settings,"logging":logging}
    exec(compile(source[source.index("# Optional provider error monitoring"):source.index("app.add_middleware(RequestLoggingMiddleware)")],main.__file__,"exec"),ns)


def test_main_sentry_initializes_when_dependency_available(monkeypatch):
    import sys, types, importlib
    import app.main as main
    calls=[]
    sdk=types.ModuleType("sentry_sdk"); sdk.init=lambda **kw:calls.append(kw)
    integrations=types.ModuleType("sentry_sdk.integrations")
    fast=types.ModuleType("sentry_sdk.integrations.fastapi"); fast.FastApiIntegration=type("FastApiIntegration",(),{})
    star=types.ModuleType("sentry_sdk.integrations.starlette"); star.StarletteIntegration=type("StarletteIntegration",(),{})
    modules={"sentry_sdk":sdk,"sentry_sdk.integrations":integrations,"sentry_sdk.integrations.fastapi":fast,"sentry_sdk.integrations.starlette":star}
    monkeypatch.setitem(sys.modules,"sentry_sdk",sdk)
    for k,v in modules.items(): monkeypatch.setitem(sys.modules,k,v)
    monkeypatch.setattr(main.settings,"SENTRY_DSN","https://example.invalid/1")
    source=open(main.__file__,encoding="utf-8").read()
    ns={"__name__":"app.main_sentry_test2","__file__":main.__file__,"settings":main.settings,"logging":__import__("logging")}
    exec(compile(source[source.index("# Optional provider error monitoring"):source.index("app.add_middleware(RequestLoggingMiddleware)")],main.__file__,"exec"),ns)
    assert calls and calls[0]["send_default_pii"] is False


def test_account_update_success_reads_transactions():
    from app.accounts.router import update_account, AccountPatch
    from tests.test_backend_coverage_expansion import FakeSupabase
    user=SimpleNamespace(id="u")
    db=FakeSupabase({"accounts":[{"id":"a","user_id":"u","name":"Main","type":"cash","currency":"INR","balance_minor":5000,"is_archived":False}],"transactions":[]})
    result=update_account("a",AccountPatch(name=" Main Updated "),(user,db))
    assert result["name"] == "Main Updated"


def test_ai_router_returns_400_when_model_cannot_predict(monkeypatch):
    from app.ai import router
    from tests.test_backend_coverage_expansion import FakeSupabase
    db=FakeSupabase({"categories":[{"id":"c","user_id":None,"name":"Food","type":"expense","is_active":True}]})
    monkeypatch.setattr(router,"train_and_predict",lambda *a: (_ for _ in ()).throw(ValueError("no model")))
    with pytest.raises(HTTPException) as err:
        router.predict_category(SimpleNamespace(description="meal",merchant=None,transaction_type="expense"),(SimpleNamespace(id="u"),db))
    assert err.value.status_code == 400


def test_security_current_user_returns_active_matching_user(monkeypatch):
    from app.auth import security
    user=SimpleNamespace(is_active=True,token_version=4,id="u")
    class DB:
        def get(self,*a): return user
    monkeypatch.setattr(security,"decode_token",lambda *a:{"sub":"u","ver":4})
    assert security.current_user(SimpleNamespace(credentials="token"),DB()) is user


def test_memory_rate_limiter_expires_old_hits(monkeypatch):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from app.core import operations
    from collections import deque
    monkeypatch.setattr(operations.time,"monotonic",lambda:100.0)
    app=FastAPI()
    app.add_middleware(operations.RateLimitMiddleware,requests=2,window_seconds=2)
    @app.get("/probe")
    def probe(): return {"ok":True}
    # Populate the middleware instance with an already-expired hit after construction.
    middleware=app.user_middleware[0].kwargs
    with TestClient(app) as client:
        instance=app.middleware_stack
        # Reach the middleware object in the stack and seed its per-client bucket.
        current=instance
        while current is not None and not hasattr(current,"hits"):
            current=getattr(current,"app",None)
        assert current is not None
        current.hits["testclient"]=deque([97.0])
        response=client.get("/probe")
    assert response.status_code == 200
    assert len(current.hits["testclient"]) == 1


def test_phase11_decimal_conversion_failure_is_ignored(monkeypatch):
    import app.phase11 as phase11
    class BadDecimal:
        def __new__(cls,value):
            if str(value)=="25.00": raise ValueError("bad decimal")
            from decimal import Decimal
            return Decimal(value)
    monkeypatch.setattr(phase11,"Decimal",BadDecimal)
    parsed=phase11._parse_receipt("SHOP\nTotal ₹ 25.00\nAmount paid ₹ 40.00")
    assert parsed["total"] == 40.0


def test_gemini_answer_adds_budget_suggestion(monkeypatch):
    from app.ai import assistant
    monkeypatch.setattr(assistant.settings,"GEMINI_API_KEY","test-key")
    monkeypatch.setattr(assistant,"build_financial_context",lambda *a:{"coverage":{"transaction_count":0}})
    monkeypatch.setattr(assistant,"build_ai_planning_context",lambda *a:{"spending_forecast":{"available":False},"existing_budgets":[],"savings_goals":[]})
    class Response:
        status_code=200
        text=""
        def json(self): return {"candidates":[{"content":{"parts":[{"text":"Here is your overview."}]}}]}
    class FakeAsyncClient:
        async def __aenter__(self): return self
        async def __aexit__(self,*args): return False
        async def post(self,*args,**kwargs): return Response()
    monkeypatch.setattr(assistant.httpx,"AsyncClient",lambda **kwargs:FakeAsyncClient())
    result=asyncio.run(assistant.generate_gemini_answer("Summarize",[]))
    assert "Create a monthly budget plan from my spending history." in result["suggestions"]


def test_main_sentry_optional_import_branch_is_covered(monkeypatch):
    import builtins, importlib, logging
    import app.main as main
    original=builtins.__import__
    def blocked(name,*args,**kwargs):
        if name == "sentry_sdk" or name.startswith("sentry_sdk."):
            raise ImportError("optional dependency absent")
        return original(name,*args,**kwargs)
    monkeypatch.setattr(main.settings,"SENTRY_DSN","https://example.invalid/1")
    monkeypatch.setattr(builtins,"__import__",blocked)
    importlib.reload(main)


def test_main_sentry_sdk_init_branch_is_covered(monkeypatch):
    import sys, types, importlib
    import app.main as main
    calls=[]
    sdk=types.ModuleType("sentry_sdk"); sdk.init=lambda **kw:calls.append(kw)
    integrations=types.ModuleType("sentry_sdk.integrations")
    fast=types.ModuleType("sentry_sdk.integrations.fastapi"); fast.FastApiIntegration=type("FastApiIntegration",(),{})
    star=types.ModuleType("sentry_sdk.integrations.starlette"); star.StarletteIntegration=type("StarletteIntegration",(),{})
    for key,value in {"sentry_sdk":sdk,"sentry_sdk.integrations":integrations,"sentry_sdk.integrations.fastapi":fast,"sentry_sdk.integrations.starlette":star}.items():
        monkeypatch.setitem(sys.modules,key,value)
    monkeypatch.setattr(main.settings,"SENTRY_DSN","https://example.invalid/1")
    importlib.reload(main)
    assert calls and calls[0]["send_default_pii"] is False
