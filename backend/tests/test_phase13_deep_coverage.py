
"""Focused branch/edge coverage for Phase 13 and previously under-tested API paths.

All external providers and Supabase calls are mocked; no production credentials or
live user data are required by this suite.
"""
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4
import hashlib
import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials


USER_ID = "11111111-1111-4111-8111-111111111111"


class FakeDB:
    def __init__(self, tables=None):
        self.tables = tables or {}
        self.calls = []
    def select(self, table, params):
        self.calls.append(("select", table, params))
        return self.tables.get(table, [])
    def insert(self, table, values):
        self.calls.append(("insert", table, values))
        if self.tables.get("_empty_insert") == table:
            return []
        row = dict(values)
        row.setdefault("id", "generated-id")
        self.tables.setdefault(table, []).append(row)
        return [row]
    def update(self, table, params, values):
        self.calls.append(("update", table, params, values))
        if self.tables.get("_empty_update") == table:
            return []
        row = {"id": "row-id", "name": "Updated", "type": "expense", "is_system": False, **values}
        return [row]
    def delete(self, table, params):
        self.calls.append(("delete", table, params))
        if self.tables.get("_empty_delete") == table:
            return []
        return [{"id": "deleted"}]


@pytest.fixture
def ctx():
    user = SimpleNamespace(id=USER_ID, email="person@example.com", access_token="token")
    return user, FakeDB()


def test_categories_all_paths(ctx):
    from app.categories import router as m
    user, db = ctx
    db.tables["categories"] = [
        {"id":"1","name":"Food","type":"expense","is_system":True},
        {"id":"2","name":"Salary","type":"income","is_system":False,"user_id":USER_ID},
        {"id":"3","name":"Both","type":"both","is_system":False,"user_id":USER_ID},
    ]
    result=m.list_categories(category_type="expense", page=1, per_page=2, ctx=ctx)
    assert result["total_count"] == 2
    assert result["categories"][0]["is_active"] is True
    assert m.list_categories(page=1, per_page=100, ctx=ctx)["total_count"] == 3
    db.tables["categories"]=[]
    with pytest.raises(HTTPException) as e:
        m.create_category(m.CategoryIn(name="Child",type="expense",parent_id="missing"),ctx=ctx)
    assert e.value.status_code == 400
    db.tables["categories"]=[{"id":"p","type":"income"}]
    with pytest.raises(HTTPException):
        m.create_category(m.CategoryIn(name="Child",type="expense",parent_id="p"),ctx=ctx)
    db.tables["categories"]=[{"id":"p","type":"both"}]
    assert m.create_category(m.CategoryIn(name="Child",type="expense",parent_id="p"),ctx=ctx)["name"]=="Child"
    db.tables["_empty_insert"]="categories"
    with pytest.raises(HTTPException) as e:
        m.create_category(m.CategoryIn(name="No row",type="expense"),ctx=ctx)
    assert e.value.status_code == 502
    with pytest.raises(HTTPException):
        m.update_category("x",m.CategoryPatch(),ctx=ctx)
    db.tables["_empty_update"]="categories"
    with pytest.raises(HTTPException) as e:
        m.update_category("x",m.CategoryPatch(name="Updated"),ctx=ctx)
    assert e.value.status_code == 404
    del db.tables["_empty_update"]
    assert m.update_category("x",m.CategoryPatch(name="Updated"),ctx=ctx)["name"]=="Updated"
    db.tables["_empty_delete"]="categories"
    assert m.archive_category("x",ctx=ctx) is None
    del db.tables["_empty_delete"]
    assert m.archive_category("x",ctx=ctx) is None


def test_profile_all_paths(ctx, monkeypatch):
    from app.user import profile as m
    _, db = ctx
    with pytest.raises(HTTPException): m.get_profile(ctx=ctx)
    db.tables["profiles"]=[{"id":USER_ID,"full_name":"A","preferred_currency":"INR","locale":"en-IN","month_start_day":1,"created_at":"a","updated_at":"b"}]
    assert m.get_profile(ctx=ctx)["email"]=="person@example.com"
    with pytest.raises(HTTPException): m.update_profile(m.ProfilePatch(),ctx=ctx)
    from app.core.config import settings
    monkeypatch.setattr(settings, "SUPABASE_URL", "https://demo.supabase.co/")
    with pytest.raises(HTTPException):
        m.update_profile(m.ProfilePatch(avatar_url="https://untrusted.example/avatar.png"),ctx=ctx)
    saved = m.update_profile(
        m.ProfilePatch(avatar_url=f"https://demo.supabase.co/storage/v1/object/public/avatars/{USER_ID}/avatar.png?v=1"),
        ctx=ctx,
    )
    assert saved["avatar_url"].endswith("avatar.png?v=1")
    assert m.update_profile(m.ProfilePatch(full_name=None),ctx=ctx)["full_name"] is None
    db.tables["_empty_update"]="profiles"
    with pytest.raises(HTTPException): m.update_profile(m.ProfilePatch(full_name="B"),ctx=ctx)
    del db.tables["_empty_update"]
    assert m.update_profile(m.ProfilePatch(full_name="B"),ctx=ctx)["full_name"]=="B"


def test_auth_supabase_endpoints(ctx, monkeypatch):
    from app.auth import login, session, oauth
    from app.core.config import settings
    user, db = ctx
    monkeypatch.setattr(settings,"SUPABASE_URL","https://example.supabase.co")
    monkeypatch.setattr(settings,"SUPABASE_ANON_KEY","anon")
    with pytest.raises(HTTPException) as e:
        login.login(login.LoginRequest(email="a@example.com",password="x"),db=None)
    assert e.value.status_code == 410
    assert login.logout(ctx=ctx)["message"]
    assert login.me(ctx=ctx)["full_name"] is None
    assert session.session(ctx=ctx)["authenticated"] is True
    db.tables["profiles"]=[{"full_name":"Person"}]
    assert session.session(ctx=ctx)["user"]["full_name"]=="Person"
    assert login.me(ctx=ctx)["full_name"]=="Person"
    monkeypatch.setattr(settings,"SUPABASE_URL","")
    monkeypatch.setattr(settings,"SUPABASE_ANON_KEY","")
    with pytest.raises(HTTPException) as e:
        oauth.google_oauth_init(oauth.OAuthStart(redirect_to="https://app.example.com/callback"))
    assert e.value.status_code == 503
    monkeypatch.setattr(settings,"SUPABASE_URL","https://demo.supabase.co/")
    monkeypatch.setattr(settings,"SUPABASE_ANON_KEY","anon")
    assert "provider=google" in oauth.google_oauth_init(oauth.OAuthStart(redirect_to="https://app.example.com/callback"))["auth_url"]


def test_ai_assistant_router_builds_scoped_context(ctx, monkeypatch):
    import asyncio
    from app.ai import assistant_router as m
    user, db = ctx
    db.tables.update({
        "transactions":[{"date":"2026-01-01","amount_minor":1000,"type":"expense","currency":"INR","category_id":"cat","description":"Lunch"}],
        "budgets":[{"name":"Food","category_id":"cat","amount_minor":10000,"currency":"INR"}],
        "goals":[{"title":"Trip","target_amount_minor":50000,"current_amount_minor":1000,"currency":"INR"}],
        "categories":[{"id":"cat","name":"Food"}],
    })
    seen={}
    async def fake_generate(*args):
        seen["args"]=args
        return {"ok":True}
    monkeypatch.setattr(m,"generate_gemini_answer",fake_generate)
    result=asyncio.run(m.chat(m.AssistantQuestion(question="How much?",history=[m.ChatMessage(role="user",text="Hi")]),ctx=ctx))
    assert seen["args"][1][0]["category_name"]=="Food"
    assert seen["args"][3] == date.today()
    assert seen["args"][4][0]["category_name"]=="Food"
    db.tables["transactions"]=[]
    db.tables["budgets"]=[]
    seen.clear()
    asyncio.run(m.chat(m.AssistantQuestion(question="Summary"),ctx=ctx))
    assert seen["args"][1]==[]


def test_financial_ai_routes(ctx, monkeypatch):
    from app.ai import financial_router as m
    user, db=ctx
    monkeypatch.setattr(m,"forecast_spending",lambda rows,months,today: {"months":months,"count":len(rows)})
    monkeypatch.setattr(m,"detect_anomalies",lambda rows,days,today: {"days":days,"count":len(rows)})
    db.tables["transactions"]=[{"type":"expense"}]
    assert m.spending_forecast(months=2,ctx=ctx)=={"months":2,"count":1}
    assert m.unusual_activity(days=14,ctx=ctx)=={"days":14,"count":1}


def test_ai_prediction_and_feedback_paths(ctx, monkeypatch):
    from app.ai import router as m
    user, db=ctx
    with pytest.raises(HTTPException) as e:
        m.predict_category(m.PredictionInput(description="Lunch"),ctx=ctx)
    assert e.value.status_code==400
    db.tables["categories"]=[{"id":"food","type":"expense","is_active":True}]
    db.tables["transactions"]=[]
    db.tables["transaction_category_feedback"]=[]
    monkeypatch.setattr(m,"train_and_predict",lambda *args: {"category_id":"food"})
    assert m.predict_category(m.PredictionInput(description="Lunch"),ctx=ctx)["category_id"]=="food"
    db.tables["transaction_category_feedback"]=[]
    original=db.select
    def select(table,params):
        if table=="transaction_category_feedback": raise HTTPException(404,"missing")
        return original(table,params)
    db.select=select
    assert m.predict_category(m.PredictionInput(description="Lunch"),ctx=ctx)["category_id"]=="food"
    db.select=original
    db.tables["categories"]=[]
    with pytest.raises(HTTPException) as e:
        m.save_feedback(m.FeedbackInput(description="Lunch",corrected_category_id="bad"),ctx=ctx)
    assert e.value.status_code==400
    db.tables["categories"]=[{"id":"food","type":"expense"}]
    db.tables["_empty_insert"]="transaction_category_feedback"
    with pytest.raises(HTTPException) as e:
        m.save_feedback(m.FeedbackInput(description="Lunch",corrected_category_id="food",amount=1.23),ctx=ctx)
    assert e.value.status_code==502
    del db.tables["_empty_insert"]
    def broken_insert(*a,**k): raise HTTPException(404,"missing table")
    db.insert=broken_insert
    with pytest.raises(HTTPException) as e:
        m.save_feedback(m.FeedbackInput(description="Lunch",corrected_category_id="food"),ctx=ctx)
    assert e.value.status_code==503


def test_categorization_edge_paths():
    from app.ai.categorization import clean_text, build_training_data, train_and_predict
    assert clean_text(None,None)==""
    assert clean_text("HTTPS://example.com/a!","Cafe")=="cafe"
    categories=[{"id":"1","name":"Custom","type":"expense","is_active":True}]
    assert build_training_data(categories,[{"category_id":"missing","description":"x"}])[0]
    result=train_and_predict(categories,"   ")
    assert result["category_id"]=="1" and result["confidence"]==0.5
    with pytest.raises(ValueError): train_and_predict([],"x")


def test_forecasting_edge_paths():
    from app.ai.forecasting import _expense_rows,daily_series,_backtest,forecast_spending,detect_anomalies
    assert _expense_rows([{"type":"income","date":"2026-01-01","amount_minor":2},{"type":"expense","date":"bad","amount_minor":3},{"type":"expense","date":"2026-01-01","amount_minor":0}])==[]
    assert daily_series([],date(2026,1,2),history_days=2)==[0,0]
    assert _backtest([1,2,3]) is None
    with pytest.raises(ValueError): forecast_spending([],0,date(2026,1,1))
    with pytest.raises(ValueError): detect_anomalies([],0,date(2026,1,1))
    short=forecast_spending([],1,date(2026,1,1))
    assert short["available"] is False
    assert detect_anomalies([],30,date(2026,1,1))["available"] is False


def test_supabase_public_key_validation(monkeypatch):
    from app.integrations import supabase as m
    from app.core.config import settings
    monkeypatch.setattr(settings,"SUPABASE_ANON_KEY","")
    with pytest.raises(HTTPException): m._validate_public_api_key()
    monkeypatch.setattr(settings,"SUPABASE_ANON_KEY","your_placeholder")
    with pytest.raises(HTTPException): m._validate_public_api_key()
    monkeypatch.setattr(settings,"SUPABASE_ANON_KEY","sb_secret_abc")
    with pytest.raises(HTTPException): m._validate_public_api_key()
    import base64,json
    payload=base64.urlsafe_b64encode(json.dumps({"role":"service_role"}).encode()).decode().rstrip("=")
    monkeypatch.setattr(settings,"SUPABASE_ANON_KEY",f"eyJ.{payload}.sig")
    with pytest.raises(HTTPException): m._validate_public_api_key()
    monkeypatch.setattr(settings,"SUPABASE_ANON_KEY","eyJ.bad.sig")
    m._validate_public_api_key()
    monkeypatch.setattr(settings,"SUPABASE_ANON_KEY","anon-public-key")
    monkeypatch.setattr(settings,"SUPABASE_URL","https://demo.supabase.co")
    rest=m.SupabaseREST("jwt")
    assert rest.headers["Authorization"]=="Bearer jwt"
    with pytest.raises(RuntimeError):
        monkeypatch.setattr(settings,"SUPABASE_URL","")
        m.SupabaseREST("jwt")


def test_money_helpers():
    from app.integrations.supabase import money_to_minor,minor_to_money
    assert money_to_minor("12.345")==1235
    assert minor_to_money(1234)==Decimal("12.34")


def test_advanced_routes_comprehensive(ctx, monkeypatch):
    from app.advanced import router as m
    from app.core.config import settings
    user, db = ctx
    # Financial health: insufficient/mixed currency, then one comparable currency.
    assert m.financial_health(ctx=ctx)["score"] is None
    assert m._minor({"amount_minor":123})==Decimal("1.23")
    db.tables.update({
        "transactions":[
            {"amount_minor":10000,"type":"income","date":"2026-01-01","currency":"INR"},
            {"amount_minor":4000,"type":"expense","date":"2026-01-02","currency":"INR"},
            {"amount_minor":500,"type":"refund","date":"2026-01-03","currency":"INR"},
            {"amount_minor":100,"type":"expense","date":"2026-02-03","currency":"INR"},
        ],
        "budgets":[{"amount_minor":5000,"currency":"INR"}],
        "goals":[{"target_amount_minor":10000,"current_amount_minor":5000,"currency":"INR"}],
        "accounts":[{"balance_minor":100000,"currency":"INR","is_archived":False}],
    })
    health=m.financial_health(ctx=ctx)
    assert health["score"] is not None and health["months_observed"]==2
    db.tables["transactions"].append({"amount_minor":1,"type":"expense","date":"2026-02-04","currency":"USD"})
    assert m.financial_health(ctx=ctx)["score"] is None
    # Exercise the one-month stability fallback.
    db.tables["transactions"]=[{"amount_minor":100,"type":"expense","date":"2026-02-03","currency":"INR"}]
    assert m.financial_health(ctx=ctx)["score"] is not None
    # Scenario is deterministic arithmetic.
    sc=m.scenario(m.ScenarioIn(monthly_income="1000",monthly_expenses="600",income_change_pct="10",expense_change_pct="5",months=2,one_time_savings="50"),ctx=ctx)
    assert sc["projected_savings"]=="990.00"
    # Cluster insufficient and sufficient paths.
    db.tables["transactions"]=[]
    assert m.spending_clusters(ctx=ctx)["status"]=="insufficient_data"
    db.tables["transactions"]=[
        {"amount_minor":1000+i*100,"type":"expense","date":f"2026-{(i%12)+1:02d}-10","category_id":str(i%3),"description":"x","currency":"INR"}
        for i in range(35)
    ]
    clusters=m.spending_clusters(ctx=ctx)
    assert clusters["status"]=="ok" and clusters["clusters"]
    # Currency identity, provider success, and provider failure.
    identity=m.currency_convert(m.CurrencyIn(amount="10",source="INR",target="INR"),ctx=ctx)
    assert identity["provider"]=="identity"
    class Resp:
        status_code=200
        def raise_for_status(self): pass
        def json(self): return {"rates":{"USD":"0.012"},"date":"2026-12-24"}
    monkeypatch.setattr(m.httpx,"get",lambda *a,**k: Resp())
    converted=m.currency_convert(m.CurrencyIn(amount="100",source="INR",target="USD"),ctx=ctx)
    assert converted["converted_amount"]=="1.20"
    def bad_get(*a,**k): raise RuntimeError("offline")
    monkeypatch.setattr(m.httpx,"get",bad_get)
    with pytest.raises(HTTPException) as exc:
        m.currency_convert(m.CurrencyIn(amount="10",source="INR",target="USD"),ctx=ctx)
    assert exc.value.status_code==502
    # Notification preferences empty, update no-row and success.
    assert m.get_notification_preferences(ctx=ctx)=={}
    db.tables["_empty_update"]="profiles"
    with pytest.raises(HTTPException): m.set_notification_preferences(m.NotificationPrefs(),ctx=ctx)
    with pytest.raises(HTTPException): m.set_notification_preferences(m.NotificationPrefs(),ctx=ctx)
    del db.tables["_empty_update"]
    assert m.set_notification_preferences(m.NotificationPrefs(email_enabled=True),ctx=ctx)["notification_settings"]["email_enabled"]
    # Shared group creation/list and group ownership/member validation.
    group=m.create_group(m.GroupIn(name="Trip"),ctx=ctx)
    assert group["name"]=="Trip"
    assert m.list_groups(ctx=ctx)["groups"]
    db.tables["shared_expense_groups"]=[]
    with pytest.raises(HTTPException): m.create_shared_expense("missing",m.SharedExpenseIn(description="Dinner",amount="10",paid_by=USER_ID,split_user_ids=[USER_ID]),ctx=ctx)
    db.tables["shared_expense_groups"]=[{"id":"g","currency":"INR","owner_id":USER_ID}]
    db.tables["shared_expense_members"]=[{"user_id":"22222222-2222-4222-8222-222222222222"}]
    with pytest.raises(HTTPException): m.create_shared_expense("g",m.SharedExpenseIn(description="Dinner",amount="10",paid_by="other",split_user_ids=[USER_ID]),ctx=ctx)
    with pytest.raises(HTTPException): m.create_shared_expense("g",m.SharedExpenseIn(description="Dinner",amount="10",paid_by=USER_ID,split_user_ids=[USER_ID,USER_ID]),ctx=ctx)
    shared=m.create_shared_expense("g",m.SharedExpenseIn(description="Dinner",amount="10.01",paid_by=USER_ID,split_user_ids=[USER_ID,"22222222-2222-4222-8222-222222222222"]),ctx=ctx)
    assert sum(x["share_minor"] for x in shared["splits"])==1001
    with pytest.raises(HTTPException): m.add_group_member("g",{},ctx=ctx)
    db.tables["shared_expense_groups"]=[]
    with pytest.raises(HTTPException): m.add_group_member("missing",{"user_id":"x"},ctx=ctx)
    db.tables["shared_expense_groups"]=[{"id":"g","currency":"INR","owner_id":USER_ID}]
    assert m.add_group_member("g",{"user_id":"x"},ctx=ctx)["user_id"]=="x"
    # Push delivery has been removed; in-app notification records remain supported.
    assert not hasattr(m, "register_push_token")
    assert not hasattr(m, "browser_push_config")
    assert not hasattr(m, "send_browser_push_test")
    # Explain reconciliation and mismatch.
    good=m.explain(m.ExplainIn(features={"food":2.0},baseline=3,prediction=5),ctx=ctx)
    assert good["contributions"][0]["feature"]=="Food"
    with pytest.raises(HTTPException): m.explain(m.ExplainIn(features={"food":2.0},baseline=3,prediction=8),ctx=ctx)


def test_assistant_financial_context_and_gemini_paths(monkeypatch):
    import asyncio
    from app.ai import assistant as m
    from app.core.config import settings
    today=date(2026,12,24)
    class FakeAsyncClient:
        def __init__(self, *args, **kwargs): pass
        async def __aenter__(self): return self
        async def __aexit__(self,*args): return False
        async def post(self,*args,**kwargs): return m.httpx.post(*args,**kwargs)
    monkeypatch.setattr(m.httpx,"AsyncClient",FakeAsyncClient)
    assert m._decimal_amount("bad")==Decimal("0")
    rows=[
        {"date":"2026-12-24","amount_minor":10000,"type":"income","currency":"INR","description":"Salary"},
        {"date":"2026-12-24","amount_minor":5000,"type":"expense","currency":"INR","category_name":"Food","merchant":"Cafe","description":"Lunch"},
        {"date":"2026-12-24","amount_minor":1000,"type":"refund","currency":"INR"},
        {"date":"not-a-date","amount_minor":100,"type":"expense"},
        {"date":"2026-12-25","amount_minor":100,"type":"expense"},
        {"date":"2026-12-24","amount_minor":0,"type":"expense"},
        {"date":"2026-12-24","amount_minor":100,"type":"transfer"},
        {"date":"2026-12-24","amount_minor":"bad","type":"expense"},
    ]
    clean=m._clean_transactions(rows,today)
    assert len(clean)==3
    assert m._period_ranges(today)["this_year"][0]==date(2026,1,1)
    summary=m._calculate_period(clean,date(2026,12,1),today)
    assert summary["currencies"]["INR"]["net_expenses_after_refunds"]=="40.00"
    empty=m.build_financial_context([],today)
    assert empty["coverage"]["transaction_count"]==0
    context=m.build_financial_context(rows,today)
    assert context["coverage"]["transaction_count"]==3
    planning=m.build_ai_planning_context(rows,
        budgets=[{"name":"Food","category_name":"Food","amount_minor":100,"currency":"INR","period":"monthly"}],
        goals=[{"title":"Trip","target_amount_minor":10000,"current_amount_minor":1000,"currency":"INR","target_date":"2027-02-01"}],
        today=today)
    assert planning["savings_goals"][0]["remaining_amount"]=="90.00"
    assert planning["data_based_recommendations"]
    # Provider configuration and input validation.
    monkeypatch.setattr(settings,"GEMINI_API_KEY","")
    with pytest.raises(HTTPException) as exc: asyncio.run(m.generate_gemini_answer("hello",[],today=today))
    assert exc.value.status_code==503
    monkeypatch.setattr(settings,"GEMINI_API_KEY","test-key")
    with pytest.raises(HTTPException): asyncio.run(m.generate_gemini_answer(" ",[],today=today))
    with pytest.raises(HTTPException): asyncio.run(m.generate_gemini_answer("x"*2001,[],today=today))
    class Response:
        status_code=200
        text=""
        def json(self): return {"candidates":[{"finishReason":"STOP","content":{"parts":[{"text":"Your summary."}]}}]}
    calls={}
    def post(url,**kwargs):
        calls["url"]=url; calls["payload"]=kwargs["json"]
        calls["headers"]=kwargs.get("headers", {})
        calls["params"]=kwargs.get("params")
        return Response()
    monkeypatch.setattr(m.httpx,"post",post)
    monkeypatch.setattr(settings,"GEMINI_MODEL","")
    monkeypatch.setattr(m,"build_ai_planning_context",lambda *a,**k: {"spending_forecast":{"available":True},"existing_budgets":[{"name":"B"}],"savings_goals":[{"title":"G"}]})
    result=asyncio.run(m.generate_gemini_answer("Summarize",rows,history=[
        {"role":"assistant","text":"Earlier"},
        {"role":"system","text":"ignore"},
        {"role":"user","text":"Question"},
        {"role":"user","text":"  "},
    ],today=today,budgets=[{"name":"B"}],goals=[{"title":"G"}]))
    assert result["provider"]=="gemini" and result["answer"]=="Your summary."
    assert "gemini-3.5-flash-lite" in calls["url"]
    assert calls["headers"].get("x-goog-api-key") == "test-key"
    assert calls["params"] is None
    assert "test-key" not in calls["url"]
    assert calls["payload"]["contents"][0]["role"]=="model"
    assert result["data_available"] is True
    # Non-2xx, no candidate and empty candidate payloads.
    class BadResponse:
        status_code=500; text="server error"
        def json(self): return {}
    monkeypatch.setattr(m.httpx,"post",lambda *a,**k:BadResponse())
    with pytest.raises(HTTPException) as exc: asyncio.run(m.generate_gemini_answer("x",[],today=today))
    assert exc.value.status_code==502
    class NoCandidates:
        status_code=200; text=""
        def json(self): return {"candidates":[]}
    monkeypatch.setattr(m.httpx,"post",lambda *a,**k:NoCandidates())
    with pytest.raises(HTTPException): asyncio.run(m.generate_gemini_answer("x",[],today=today))
    class EmptyAnswer:
        status_code=200; text=""
        def json(self): return {"candidates":[{"finishReason":"MAX_TOKENS","content":{"parts":[{"inline_data":"x"}]}}]}
    monkeypatch.setattr(m.httpx,"post",lambda *a,**k:EmptyAnswer())
    with pytest.raises(HTTPException): asyncio.run(m.generate_gemini_answer("x",[],today=today))
    import httpx as httpx_lib
    monkeypatch.setattr(m.httpx,"post",lambda *a,**k: (_ for _ in ()).throw(httpx_lib.TimeoutException("timeout")))
    with pytest.raises(HTTPException) as exc: asyncio.run(m.generate_gemini_answer("x",[],today=today))
    assert exc.value.status_code==504
    monkeypatch.setattr(m.httpx,"post",lambda *a,**k: (_ for _ in ()).throw(httpx_lib.ConnectError("offline")))
    with pytest.raises(HTTPException) as exc: asyncio.run(m.generate_gemini_answer("x",[],today=today))
    assert exc.value.status_code==502


def test_legacy_auth_routes_and_password_recovery(client, monkeypatch):
    from app.core.config import settings
    from app.db import SessionLocal, UserRecord, PasswordResetRecord
    from app.auth import register as reg, login as log, reset
    from app.auth.security import hash_password, issue_pair
    monkeypatch.setattr(settings,"SUPABASE_URL","")
    monkeypatch.setattr(settings,"SMTP_HOST","")
    monkeypatch.setattr(settings,"SMTP_USER","")
    monkeypatch.setattr(settings,"SMTP_PASSWORD","")
    monkeypatch.setattr(settings,"SMTP_FROM","")
    with SessionLocal() as db:
        # Register creates a local compatibility account and rejects duplicates.
        data=reg.RegisterRequest(email="local@example.com",password="StrongPassword123",full_name="Local")
        created=reg.register(data,db)
        assert created.user["email"]=="local@example.com"
        with pytest.raises(HTTPException) as exc: reg.register(data,db)
        assert exc.value.status_code==409
        # Login success, invalid credentials and inactive accounts.
        auth=log.login(log.LoginRequest(email="local@example.com",password="StrongPassword123"),db)
        assert auth.user["id"]==created.user["id"]
        with pytest.raises(HTTPException): log.login(log.LoginRequest(email="local@example.com",password="wrong"),db)
        user=db.get(UserRecord,created.user["id"])
        user.is_active=False; db.commit()
        with pytest.raises(HTTPException): log.login(log.LoginRequest(email="local@example.com",password="StrongPassword123"),db)
        user.is_active=True; db.commit()
        # Refresh rotates token version and invalidates previous refresh tokens.
        pair=issue_pair(user)
        renewed=log.refresh(log.RefreshRequest(refresh_token=pair["refresh_token"]),db)
        assert renewed.user["id"]==user.id
        with pytest.raises(HTTPException): log.refresh(log.RefreshRequest(refresh_token=pair["refresh_token"]),db)
        user.is_active=False; db.commit()
        pair2=issue_pair(user)
        with pytest.raises(HTTPException): log.refresh(log.RefreshRequest(refresh_token=pair2["refresh_token"]),db)
        user.is_active=True; db.commit()
        # Reset request is unavailable until SMTP configuration is complete.
        with pytest.raises(HTTPException) as exc:
            reset.request_reset(reset.ResetRequest(email="local@example.com"),db)
        assert exc.value.status_code==503
        monkeypatch.setattr(settings,"SMTP_HOST","smtp.example.com")
        monkeypatch.setattr(settings,"SMTP_USER","sender")
        monkeypatch.setattr(settings,"SMTP_PASSWORD","password")
        monkeypatch.setattr(settings,"SMTP_FROM","noreply@example.com")
        monkeypatch.setattr(reset,"send_reset_email",lambda email,token: (_ for _ in ()).throw(RuntimeError("mail down")))
        # Delivery failures remain indistinguishable from unknown accounts and remove the token row.
        response=reset.request_reset(reset.ResetRequest(email="local@example.com"),db)
        assert "If an account exists" in response["message"]
        assert db.query(PasswordResetRecord).count()==0
        monkeypatch.setattr(reset,"send_reset_email",lambda email,token: None)
        reset.request_reset(reset.ResetRequest(email="local@example.com"),db)
        record=db.query(PasswordResetRecord).order_by(PasswordResetRecord.expires_at.desc()).first()
        token_record=record
        # Recover the original raw token by intercepting the email callback.
        captured={}
        monkeypatch.setattr(reset,"send_reset_email",lambda email,token: captured.update(token=token))
        reset.request_reset(reset.ResetRequest(email="local@example.com"),db)
        assert captured["token"]
        result=reset.confirm_reset(reset.ResetConfirm(token=captured["token"],new_password="NewStrongPassword123"),db)
        assert "reset" in result["message"]
        # Reuse is rejected (single-use token).
        with pytest.raises(HTTPException): reset.confirm_reset(reset.ResetConfirm(token=captured["token"],new_password="AnotherPassword123"),db)
        # Unknown and expired reset tokens are rejected.
        with pytest.raises(HTTPException): reset.confirm_reset(reset.ResetConfirm(token="x"*32,new_password="NewStrongPassword123"),db)
        expired=PasswordResetRecord(id=str(uuid4()),user_id=user.id,token_hash=hashlib.sha256(b"expired-token-1234567890").hexdigest(),expires_at=datetime.now(timezone.utc)-timedelta(days=1))
        db.add(expired);db.commit()
        with pytest.raises(HTTPException): reset.confirm_reset(reset.ResetConfirm(token="expired-token-1234567890",new_password="NewStrongPassword123"),db)
        # Existing but inactive user is rejected.
        user.is_active=False
        inactive_token="inactive-token-1234567890"
        inactive=PasswordResetRecord(id=str(uuid4()),user_id=user.id,token_hash=hashlib.sha256(inactive_token.encode()).hexdigest(),expires_at=datetime.now(timezone.utc)+timedelta(minutes=10))
        db.add(inactive);db.commit()
        with pytest.raises(HTTPException): reset.confirm_reset(reset.ResetConfirm(token=inactive_token,new_password="NewStrongPassword123"),db)
        # Supabase configuration routes all local credential flows to Supabase Auth.
        monkeypatch.setattr(settings,"SUPABASE_URL","https://demo.supabase.co")
        with pytest.raises(HTTPException): reg.register(data,db)
        with pytest.raises(HTTPException): log.login(log.LoginRequest(email="local@example.com",password="x"),db)
        with pytest.raises(HTTPException): reset.request_reset(reset.ResetRequest(email="local@example.com"),db)
        with pytest.raises(HTTPException): reset.confirm_reset(reset.ResetConfirm(token="x"*32,new_password="NewStrongPassword123"),db)


def test_reset_email_transport(monkeypatch):
    from app.auth import reset
    from app.core.config import settings
    monkeypatch.setattr(settings,"SMTP_HOST","smtp.example.com")
    monkeypatch.setattr(settings,"SMTP_USER","user")
    monkeypatch.setattr(settings,"SMTP_PASSWORD","pass")
    monkeypatch.setattr(settings,"SMTP_FROM","from@example.com")
    monkeypatch.setattr(settings,"PASSWORD_RESET_REDIRECT_URL","https://app.example.com/reset")
    class SMTP:
        def __init__(self,*a,**k): self.sent=False
        def __enter__(self): return self
        def __exit__(self,*a): return False
        def starttls(self): pass
        def login(self,*a): pass
        def send_message(self,msg): self.sent=True
    monkeypatch.setattr(reset.smtplib,"SMTP",SMTP)
    reset.send_reset_email("person@example.com","one-time-token")
    class BrokenSMTP(SMTP):
        def starttls(self): raise OSError("tls failed")
    monkeypatch.setattr(reset.smtplib,"SMTP",BrokenSMTP)
    with pytest.raises(HTTPException) as exc: reset.send_reset_email("person@example.com","token")
    assert exc.value.status_code==502


def test_supabase_rest_http_and_auth_context(monkeypatch):
    from app.integrations import supabase as m
    from app.core.config import settings
    monkeypatch.setattr(settings,"SUPABASE_URL","https://demo.supabase.co/")
    monkeypatch.setattr(settings,"SUPABASE_ANON_KEY","anon")
    class Response:
        def __init__(self,status=200,content=b'[]',payload=None,text=""):
            self.status_code=status; self.content=content; self._payload=payload; self.text=text
        def json(self):
            if isinstance(self._payload,Exception): raise self._payload
            return self._payload if self._payload is not None else []
    rest=m.SupabaseREST("access")
    monkeypatch.setattr(m.httpx,"request",lambda *a,**k:Response(payload=[{"id":"1"}]))
    assert rest.select("accounts",{})==[{"id":"1"}]
    assert rest.insert("accounts",{"name":"x"})==[{"id":"1"}]
    assert rest.update("accounts",{},{"name":"y"})==[{"id":"1"}]
    assert rest.delete("accounts",{})==[{"id":"1"}]
    monkeypatch.setattr(m.httpx,"request",lambda *a,**k:Response(status=204,content=b""))
    assert rest.select("accounts",{})==[]
    monkeypatch.setattr(m.httpx,"request",lambda *a,**k:Response(status=200,content=b"not-json",payload=ValueError()))
    assert rest.select("accounts",{})==[]
    monkeypatch.setattr(m.httpx,"request",lambda *a,**k:Response(status=406,payload={"message":"not found"}))
    with pytest.raises(HTTPException) as exc: rest.select("accounts",{})
    assert exc.value.status_code==404
    monkeypatch.setattr(m.httpx,"request",lambda *a,**k:Response(status=403,payload={"details":"denied"}))
    with pytest.raises(HTTPException) as exc: rest.select("accounts",{})
    assert exc.value.status_code==403 and exc.value.detail=="denied"
    import httpx as hx
    monkeypatch.setattr(m.httpx,"request",lambda *a,**k: (_ for _ in ()).throw(hx.ConnectError("offline")))
    with pytest.raises(HTTPException) as exc: rest.select("accounts",{})
    assert exc.value.status_code==502
    class AuthResponse:
        status_code=200
        def json(self): return {"id":USER_ID,"email":"person@example.com"}
    monkeypatch.setattr(m.httpx,"get",lambda *a,**k:AuthResponse())
    credentials=HTTPAuthorizationCredentials(scheme="Bearer",credentials="token")
    user,client=m.get_supabase_context(credentials)
    assert user.id==USER_ID and isinstance(client,m.SupabaseREST)
    class Unauthorized:
        status_code=401
        def json(self): return {}
    monkeypatch.setattr(m.httpx,"get",lambda *a,**k:Unauthorized())
    with pytest.raises(HTTPException) as exc: m.get_supabase_context(credentials)
    assert exc.value.status_code==401
    class BadIdentity:
        status_code=200
        def json(self): return {"id":"not-a-uuid"}
    monkeypatch.setattr(m.httpx,"get",lambda *a,**k:BadIdentity())
    with pytest.raises(HTTPException) as exc: m.get_supabase_context(credentials)
    assert exc.value.status_code==401
    monkeypatch.setattr(m.httpx,"get",lambda *a,**k: (_ for _ in ()).throw(hx.ConnectError("offline")))
    with pytest.raises(HTTPException) as exc: m.get_supabase_context(credentials)
    assert exc.value.status_code==502
    monkeypatch.setattr(settings,"SUPABASE_URL","")
    with pytest.raises(HTTPException) as exc: m.get_supabase_context(credentials)
    assert exc.value.status_code==503


def test_verify_token_and_security_helpers(monkeypatch):
    import asyncio
    import importlib
    v=importlib.import_module("app.auth.verify_token")
    s=importlib.import_module("app.auth.security")
    from app.core.config import settings
    from app.db import UserRecord
    token_user=SimpleNamespace(id=USER_ID,email="person@example.com",full_name="Person",is_active=True,token_version=0)
    pair=s.issue_pair(token_user)
    credentials=HTTPAuthorizationCredentials(scheme="Bearer",credentials=pair["access_token"])
    payload=asyncio.run(v.verify_token(credentials))
    assert payload.sub==USER_ID and payload.role=="user"
    active=asyncio.run(v.get_current_user(token_user))
    assert active.id==USER_ID
    assert asyncio.run(v.get_current_active_user(active))==active
    monkeypatch.setattr(settings,"SUPABASE_URL","")
    monkeypatch.setattr(settings,"SUPABASE_ANON_KEY","")
    assert asyncio.run(v.verify_supabase_token("token")) is False
    monkeypatch.setattr(settings,"SUPABASE_URL","https://demo.supabase.co")
    monkeypatch.setattr(settings,"SUPABASE_ANON_KEY","anon")
    import httpx as hx
    class AsyncResponse:
        status_code=200
    class AsyncClient:
        def __init__(self,*a,**k): pass
        async def __aenter__(self): return self
        async def __aexit__(self,*a): pass
        async def get(self,*a,**k): return AsyncResponse()
    monkeypatch.setattr(hx,"AsyncClient",AsyncClient)
    assert asyncio.run(v.verify_supabase_token("token")) is True
    class BadClient(AsyncClient):
        async def get(self,*a,**k): raise hx.ConnectError("offline")
    monkeypatch.setattr(hx,"AsyncClient",BadClient)
    assert asyncio.run(v.verify_supabase_token("token")) is False
    # Security token malformed/expired/signature mismatch and password helpers.
    with pytest.raises(Exception): s.decode_token("not-a-token")
    assert s.verify_password("correct",s.hash_password("correct")) is True
    assert s.verify_password("wrong",s.hash_password("correct")) is False
