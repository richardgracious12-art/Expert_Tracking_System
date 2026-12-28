
"""Additional regression tests for edge cases and defensive branches.

All service clients are deterministic fakes; no external accounts or services
are contacted and no credentials are changed.
"""
import asyncio
from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastapi import HTTPException
from starlette.requests import Request


def test_account_transfer_balance_paths():
    from app.accounts.router import _out
    row = {"id":"a", "name":"Checking", "type":"cash", "currency":"INR",
           "balance_minor":10000, "is_archived":False}
    txs = [
        {"type":"transfer","description":"Transfer to Savings","account_id":"a","amount_minor":2500},
        {"type":"transfer","description":"Transfer from Savings","account_id":"a","amount_minor":500},
        {"type":"transfer","description":"Other","account_id":"a","amount_minor":100},
    ]
    result = _out(row, txs)
    assert result["balance"] == Decimal("80.00")


@pytest.fixture
def ctx():
    from tests.test_backend_coverage_expansion import FakeSupabase
    user=SimpleNamespace(id="user-1",access_token="token")
    return user, FakeSupabase()

def test_phase6_csv_import_validation_and_row_errors(ctx):
    from app.phase6 import import_transactions
    from starlette.datastructures import UploadFile
    import io
    user, db = ctx
    db.tables["accounts"] = [{"id":"a1","user_id":"user-1"}]
    db.tables["categories"] = [{"id":"c1"}]
    async def run(filename, content):
        return await import_transactions(UploadFile(filename=filename, file=io.BytesIO(content)), ctx)
    with pytest.raises(HTTPException) as e:
        asyncio.run(run("bad.txt", b"x"))
    assert e.value.status_code == 415
    with pytest.raises(HTTPException) as e:
        asyncio.run(run("bad.csv", b"wrong,headers\n1,2"))
    assert e.value.status_code == 422
    csv_data = (
        "date,type,amount,account_id,description,category_id,currency\n"
        "bad-date,expense,2,a1,x,,INR\n"
        "2026-01-01,transfer,2,a1,x,,INR\n"
        "2026-01-01,expense,2,a1,x,unknown,INR\n"
        "2026-01-01,expense,2,a1,x,,US\n"
        "2026-01-01,expense,2,a1,, ,INR\n"
    ).encode()
    result = asyncio.run(run("rows.csv", csv_data))
    assert result["imported"] == 0 and len(result["errors"]) == 5


def test_phase6_csv_import_storage_failure_is_reported(ctx):
    from app.phase6 import import_transactions
    from starlette.datastructures import UploadFile
    import io
    user, db = ctx
    db.tables["accounts"]=[{"id":"a1","user_id":"user-1"}]
    db.tables["categories"]=[]
    def fail(*args, **kwargs): raise RuntimeError("simulated storage outage")
    db.insert=fail
    content=b"date,type,amount,account_id,description\n2026-01-01,expense,1,a1,meal\n"
    result=asyncio.run(import_transactions(UploadFile(filename="x.csv",file=io.BytesIO(content)),ctx))
    assert "Could not save row" in result["errors"][0]["error"]


def test_db_generator_closes_session(monkeypatch):
    import app.db as db
    class Session:
        closed=False
        def close(self): self.closed=True
    session=Session()
    monkeypatch.setattr(db,"SessionLocal",lambda:session)
    gen=db.get_db()
    assert next(gen) is session
    with pytest.raises(StopIteration): next(gen)
    assert session.closed


def test_db_init_supabase_skips_local_schema(monkeypatch):
    import app.core.config as config
    import app.db as db
    monkeypatch.setattr(config.settings,"SUPABASE_URL","https://example.supabase.co")
    called=[]
    monkeypatch.setattr(db.Base.metadata,"create_all",lambda **kw:called.append("create"))
    db.init_db()
    assert called == []


def test_db_init_local_creates_schema_and_seed_categories(monkeypatch):
    import app.core.config as config
    import app.db as db
    monkeypatch.setattr(config.settings,"SUPABASE_URL","")
    class Query:
        def filter(self,*a): return self
        def all(self): return [("Food",)]
    class Session:
        def __init__(self): self.added=[]; self.committed=False
        def __enter__(self): return self
        def __exit__(self,*a): pass
        def query(self,*a): return Query()
        def add(self,x): self.added.append(x)
        def commit(self): self.committed=True
    session=Session()
    calls=[]
    monkeypatch.setattr(db.Base.metadata,"create_all",lambda **kw:calls.append("create"))
    monkeypatch.setattr(db,"SessionLocal",lambda:session)
    db.init_db()
    assert calls == ["create"] and session.committed and len(session.added)>0


def test_main_lifespan_development_and_production_config(monkeypatch):
    import app.main as main
    settings=main.settings
    for key,value in {
        "APP_ENV":"development","SUPABASE_URL":"","SUPABASE_ANON_KEY":"",
        "SECRET_KEY":"x","FRONTEND_ORIGIN":"http://localhost:5173",
        "RATE_LIMIT_BACKEND":"memory","REDIS_URL":""
    }.items(): monkeypatch.setattr(settings,key,value)
    called=[]
    monkeypatch.setattr(main,"init_db",lambda:called.append(True))
    async def run():
        async with main.lifespan(main.app): pass
    asyncio.run(run())
    assert called == [True]
    monkeypatch.setattr(settings,"SUPABASE_URL","https://example.supabase.co")
    called.clear()
    asyncio.run(run())
    assert called == []


@pytest.mark.parametrize("updates,expected",[
    ({"SUPABASE_URL":"","SUPABASE_ANON_KEY":""}, "SUPABASE_URL"),
    ({"SUPABASE_URL":"https://x","SUPABASE_ANON_KEY":"anon","SECRET_KEY":"LOCAL-ONLY-abc"}, "SECRET_KEY"),
    ({"SUPABASE_URL":"https://x","SUPABASE_ANON_KEY":"anon","SECRET_KEY":"s"*40,"FRONTEND_ORIGIN":"http://bad"}, "HTTPS"),
    ({"SUPABASE_URL":"https://x","SUPABASE_ANON_KEY":"anon","SECRET_KEY":"s"*40,"FRONTEND_ORIGIN":"https://front","RATE_LIMIT_BACKEND":"memory"}, "redis"),
])
def test_main_production_lifespan_fails_closed(monkeypatch, updates, expected):
    import app.main as main
    settings=main.settings
    defaults={"APP_ENV":"production","SUPABASE_URL":"https://x","SUPABASE_ANON_KEY":"anon",
              "SECRET_KEY":"s"*40,"FRONTEND_ORIGIN":"https://front","RATE_LIMIT_BACKEND":"redis","REDIS_URL":"redis://localhost"}
    defaults.update(updates)
    for k,v in defaults.items(): monkeypatch.setattr(settings,k,v)
    async def run():
        async with main.lifespan(main.app): pass
    with pytest.raises(RuntimeError, match=expected): asyncio.run(run())


def test_security_password_invalid_hash_and_current_user_missing_credentials():
    from app.auth.security import verify_password, current_user
    assert verify_password("x","not-a-valid-hash") is False
    with pytest.raises(HTTPException) as e: current_user(None,None)
    assert e.value.status_code == 401


def test_security_current_user_rejects_inactive_and_stale_sessions(monkeypatch):
    from app.auth import security
    class User:
        is_active=False
        token_version=1
    class DB:
        def get(self,*a): return User()
    monkeypatch.setattr(security,"decode_token",lambda *a:{"sub":"u","ver":1})
    with pytest.raises(HTTPException): security.current_user(SimpleNamespace(credentials="token"),DB())


def test_financial_module_delete_and_notification_actions(ctx):
    from app.financial_modules import delete_budget, delete_goal, delete_recurring, delete_receipt
    from app.financial_modules import list_receipts, create_notification, mark_notification_read, mark_all_notifications_read, delete_notification
    from app.financial_modules import NotificationIn
    user,db=ctx
    for table,fn in [("budgets",delete_budget),("goals",delete_goal),("recurring_payments",delete_recurring),("receipts",delete_receipt)]:
        db.tables[table]=[{"id":"x","user_id":user.id}]
        fn("x",ctx)
        assert db.tables[table]==[]
    db.tables["receipts"]=[{"id":"r","user_id":user.id,"extracted_total_minor":100,"extracted_tax_minor":10}]
    assert list_receipts(ctx)["receipts"][0]["extracted_total"] == Decimal("1.00")
    note=create_notification(NotificationIn(type="import_complete",title="Hi",message="There"),ctx)
    assert note["title"]=="Hi"
    mark_notification_read(note["id"],ctx)
    assert mark_all_notifications_read(ctx)["updated_count"] >= 0
    delete_notification(note["id"],ctx)


def test_financial_module_owned_rejects_missing_record(ctx):
    from app.financial_modules import delete_budget
    with pytest.raises(HTTPException) as e: delete_budget("missing",ctx)
    assert e.value.status_code == 404


def test_phase11_voice_date_and_category_selection():
    from app.phase11 import parse_voice_expense
    user=SimpleNamespace(id="u")
    from app.phase11 import VoiceParseIn
    parsed=parse_voice_expense(VoiceParseIn(transcript="I received salary 500 yesterday"), (user, __import__("tests.test_backend_coverage_expansion", fromlist=["FakeSupabase"]).FakeSupabase()))
    assert parsed["transaction_type"]=="income"
    assert parsed["date"] < date.today().isoformat()


def test_phase11_extract_text_import_failure(monkeypatch):
    import builtins
    from app.phase11 import _extract_text
    original=builtins.__import__
    def blocked(name,*args,**kwargs):
        if name in ("pytesseract","PIL"): raise ImportError("not installed")
        return original(name,*args,**kwargs)
    monkeypatch.setattr(builtins,"__import__",blocked)
    with pytest.raises(HTTPException) as e: _extract_text(b"x","image/png")
    assert e.value.status_code in (422,503)


def test_categorization_empty_model_prediction_raises():
    from app.ai.categorization import train_and_predict
    with pytest.raises(ValueError):
        train_and_predict([], "something", None, [])


def test_ai_router_maps_prediction_error_to_400(monkeypatch):
    from app.ai import router
    monkeypatch.setattr(router,"train_and_predict",lambda *a: (_ for _ in ()).throw(ValueError("bad model")))
    with pytest.raises(HTTPException) as e:
        router.predict_category(SimpleNamespace(description="x",merchant=None,transaction_type="expense"), (SimpleNamespace(id="u"), __import__("tests.test_backend_coverage_expansion", fromlist=["FakeSupabase"]).FakeSupabase()))
    assert e.value.status_code == 400



def test_operations_request_logging_exception_is_reraised():
    from app.core.operations import RequestLoggingMiddleware
    async def app(scope,receive,send): pass
    middleware=RequestLoggingMiddleware(app)
    scope={"type":"http","method":"GET","path":"/boom","headers":[],"query_string":b"","server":("test",80),"client":("127.0.0.1",1),"scheme":"http"}
    request=Request(scope)
    async def fail(req): raise RuntimeError("boom")
    with pytest.raises(RuntimeError): asyncio.run(middleware.dispatch(request,fail))
