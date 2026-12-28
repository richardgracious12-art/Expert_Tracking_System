"""Focused regression tests for uncovered defensive and boundary branches."""
from datetime import date
from decimal import Decimal
from types import SimpleNamespace
import sys, types
import pytest
from fastapi import HTTPException, Request

from tests.test_backend_coverage_expansion import FakeSupabase

UID = "coverage-user"
def ctx(tables=None):
    return (SimpleNamespace(id=UID, access_token="jwt"), FakeSupabase(tables or {}))


def test_phase6_csv_import_validation_and_save_failures():
    import asyncio
    from starlette.datastructures import UploadFile, Headers
    from io import BytesIO
    from app.phase6 import import_transactions
    user, db = ctx({"accounts":[{"id":"a","user_id":UID}], "categories":[{"id":"c","user_id":UID}]})
    def upload(name, content):
        return UploadFile(filename=name, file=BytesIO(content), headers=Headers({"content-type":"text/csv"}))
    with pytest.raises(HTTPException) as e:
        asyncio.run(import_transactions(upload("bad.txt", b"x"), (user,db)))
    assert e.value.status_code == 415
    with pytest.raises(HTTPException) as e:
        asyncio.run(import_transactions(upload("bad.csv", b"date,type"), (user,db)))
    assert e.value.status_code == 422
    rows = (b"date,type,amount,account_id,description,currency,category_id\n"
            b"2026-01-01,expense,10.00,a,Meal,INR,c\n"
            b"2026-01-01,expense,10.00,a,meal,INR,c\n"
            b"bad-date,expense,10,a,Oops,INR,c\n"
            b"2026-01-02,transfer,10,a,Unsupported,INR,c\n"
            b"2026-01-02,expense,0,a,Zero,INR,c\n"
            b"2026-01-02,expense,10,other,Wrong account,INR,c\n"
            b"2026-01-02,expense,10,a,Wrong category,INR,nope\n"
            b"2026-01-02,expense,10,a,Bad currency,IN\n"
            b"2026-01-02,expense,10,a,,INR,c\n")
    result = asyncio.run(import_transactions(upload("rows.csv", rows), (user,db)))
    assert result["imported"] == 1 and result["duplicates_skipped"] == 1
    assert len(result["errors"]) == 7


def test_phase6_csv_import_handles_insert_exception():
    import asyncio
    from io import BytesIO
    from starlette.datastructures import UploadFile
    from app.phase6 import import_transactions
    user, db = ctx({"accounts":[{"id":"a","user_id":UID}], "categories":[]})
    def fail(*a, **k): raise RuntimeError("database unavailable")
    db.insert = fail
    file = UploadFile(filename="rows.csv", file=BytesIO(b"date,type,amount,account_id,description\n2026-01-01,expense,2,a,Tea\n"))
    result = asyncio.run(import_transactions(file,(user,db)))
    assert "Could not save row" in result["errors"][0]["error"]


def test_phase11_pdf_and_image_failure_branches(monkeypatch):
    from app.phase11 import _extract_text
    # Missing PDF dependency is reported as a controlled 503.
    monkeypatch.setitem(sys.modules, "pypdf", None)
    with pytest.raises(HTTPException) as e:
        _extract_text(b"pdf", "application/pdf")
    assert e.value.status_code == 503
    # A scanned PDF with no embedded text is rejected.
    pdf = types.ModuleType("pypdf")
    class Page:
        def extract_text(self): return ""
    class Reader:
        def __init__(self, stream): self.pages=[Page()]
    pdf.PdfReader=Reader
    monkeypatch.setitem(sys.modules,"pypdf",pdf)
    monkeypatch.setitem(sys.modules,"PIL",types.ModuleType("PIL"))
    monkeypatch.setitem(sys.modules,"PIL.Image",types.SimpleNamespace(open=lambda s: None))
    monkeypatch.setitem(sys.modules,"pytesseract",types.SimpleNamespace(image_to_string=lambda i:""))
    with pytest.raises(HTTPException) as e:
        _extract_text(b"pdf", "application/pdf")
    assert e.value.status_code == 422
    with pytest.raises(HTTPException) as e:
        _extract_text(b"image", "image/png")
    assert e.value.status_code == 422


def test_phase11_scan_storage_exception_oversize_and_empty_text(monkeypatch):
    from app.phase11 import scan_receipt, MAX_BYTES
    from app.core.config import settings
    user=SimpleNamespace(id=UID, access_token="jwt")
    receipt={"id":"r","user_id":UID,"file_path":f"{UID}/r.jpg","mime_type":"image/jpeg"}
    monkeypatch.setattr(settings,"SUPABASE_URL","https://example.supabase.co")
    monkeypatch.setattr(settings,"SUPABASE_ANON_KEY","anon")
    db=FakeSupabase({"receipts":[receipt]})
    import app.phase11 as m
    def network_error(*a,**k): raise m.httpx.ConnectError("offline")
    monkeypatch.setattr(m.httpx,"get",network_error)
    with pytest.raises(HTTPException) as e: scan_receipt("r",(user,db))
    assert e.value.status_code == 502
    class Resp: status_code=200; content=b"x"*(MAX_BYTES+1)
    monkeypatch.setattr(m.httpx,"get",lambda *a,**k:Resp())
    with pytest.raises(HTTPException) as e: scan_receipt("r",(user,FakeSupabase({"receipts":[receipt]})))
    assert e.value.status_code == 413
    Resp.content=b"image"
    monkeypatch.setattr(m,"_extract_text",lambda *a:("   ","ocr"))
    with pytest.raises(HTTPException) as e: scan_receipt("r",(user,FakeSupabase({"receipts":[receipt]})))
    assert e.value.status_code == 422


def test_transaction_get_pair_and_update_validation_paths():
    from app.transactions import router as m
    user=SimpleNamespace(id=UID,access_token="jwt")
    source={"id":"out","user_id":UID,"type":"transfer","description":"Transfer to Bank","amount_minor":1000,"date":"2026-01-01","account_id":"a","currency":"INR","transfer_pair_id":"missing"}
    db=FakeSupabase({"transactions":[source]})
    assert m.get_transaction("out",(user,db))["dest_account_id"] is None
    with pytest.raises(HTTPException) as e: m.get_transaction("absent",(user,db))
    assert e.value.status_code==404
    transfer={**source,"id":"t","transfer_pair_id":None}
    db=FakeSupabase({"transactions":[transfer]})
    with pytest.raises(HTTPException): m.update_transaction("t",m.TransactionPatch(description="x"),(user,db))
    expense={"id":"e","user_id":UID,"type":"expense","amount_minor":1000,"date":"2026-01-01","account_id":"a","currency":"INR","description":"Lunch"}
    db=FakeSupabase({"transactions":[expense,{"id":"refund","user_id":UID,"type":"refund","refund_original_id":"e","amount_minor":600}],"categories":[]})
    with pytest.raises(HTTPException): m.update_transaction("e",m.TransactionPatch(amount=Decimal("5")),(user,db))
    with pytest.raises(HTTPException): m.update_transaction("e",m.TransactionPatch(category_id="missing"),(user,db))
    db.update=lambda *a,**k: []
    with pytest.raises(HTTPException): m.update_transaction("e",m.TransactionPatch(description="new"),(user,db))
    with pytest.raises(HTTPException): m.delete_transaction("missing",(user,db))


def test_transaction_balances_transfer_in_and_get_transfer_pair():
    from app.transactions import router as m
    user=SimpleNamespace(id=UID,access_token="jwt")
    out={"id":"o","user_id":UID,"type":"transfer","description":"Transfer to Bank","amount_minor":500,"date":"2026-01-01","account_id":"a","currency":"INR","transfer_pair_id":"i"}
    inc={"id":"i","user_id":UID,"type":"transfer","description":"Transfer from Wallet","amount_minor":500,"date":"2026-01-01","account_id":"b","currency":"INR","transfer_pair_id":"o"}
    db=FakeSupabase({"accounts":[{"id":"a","user_id":UID,"is_archived":False,"name":"Wallet","currency":"INR","balance_minor":1000},{"id":"b","user_id":UID,"is_archived":False,"name":"Bank","currency":"INR","balance_minor":1000}],"transactions":[out,inc]})
    assert m.balances((user,db))["accounts"][0]["balance"] == Decimal("5.00")
    assert m.get_transaction("i",(user,db))["source_account_id"] == "a"


def test_transaction_delete_transfer_removes_pair():
    from app.transactions import router as m
    user=SimpleNamespace(id=UID,access_token="jwt")
    out={"id":"o","user_id":UID,"type":"transfer","description":"Transfer to Bank","amount_minor":500,"date":"2026-01-01","account_id":"a","currency":"INR","transfer_pair_id":"i"}
    inc={**out,"id":"i","description":"Transfer from Wallet","account_id":"b","transfer_pair_id":"o"}
    db=FakeSupabase({"transactions":[out,inc]})
    m.delete_transaction("o",(user,db))
    assert db.tables["transactions"] == []


def test_phase6_export_and_upload_size_utf8_guards():
    import asyncio
    from io import BytesIO
    from starlette.datastructures import UploadFile
    from app.phase6 import export_transactions, import_transactions
    user, db = ctx({"transactions":[{"id":"t","user_id":UID,"date":"2026-01-01","type":"expense","amount_minor":1234,"currency":"INR","account_id":"a","category_id":None,"description":"Tea","merchant":None,"payment_method":None}]})
    response = export_transactions((user,db))
    async def collect():
        return "".join([chunk async for chunk in response.body_iterator])
    body = asyncio.run(collect())
    assert "smartspend-transactions.csv" in response.headers["content-disposition"]
    assert "12.34" in body
    huge = UploadFile(filename="huge.csv", file=BytesIO(b"x"*(5*1024*1024+1)))
    with pytest.raises(HTTPException) as e:
        asyncio.run(import_transactions(huge,(user,db)))
    assert e.value.status_code == 413
    invalid = UploadFile(filename="bad.csv", file=BytesIO(b"\xff\xfe\xfa"))
    with pytest.raises(HTTPException) as e:
        asyncio.run(import_transactions(invalid,(user,db)))
    assert e.value.status_code == 422


def test_rate_limit_middleware_exempt_options_and_local_window(monkeypatch):
    import asyncio
    from starlette.requests import Request
    from starlette.responses import Response
    from app.core.operations import RateLimitMiddleware
    def req(path='/api/x', method='GET', client=('127.0.0.1', 1234)):
        return Request({'type':'http','asgi':{'version':'3.0'},'http_version':'1.1','method':method,'scheme':'http','path':path,'raw_path':path.encode(),'query_string':b'','headers':[], 'client':client,'server':('test',80)})
    middleware=RateLimitMiddleware(lambda s,r,se:None, requests=1, window_seconds=30)
    async def ok(request): return Response('ok')
    assert asyncio.run(middleware.dispatch(req('/health'),ok)).status_code == 200
    assert asyncio.run(middleware.dispatch(req(method='OPTIONS'),ok)).status_code == 200
    assert asyncio.run(middleware.dispatch(req(),ok)).status_code == 200
    blocked=asyncio.run(middleware.dispatch(req(),ok))
    assert blocked.status_code == 429 and blocked.headers['Retry-After']


def test_rate_limit_redis_allow_deny_and_store_failure(monkeypatch):
    import asyncio
    from starlette.requests import Request
    from starlette.responses import Response
    from app.core.operations import RateLimitMiddleware
    request=Request({'type':'http','asgi':{'version':'3.0'},'http_version':'1.1','method':'GET','scheme':'http','path':'/api/x','raw_path':b'/api/x','query_string':b'','headers':[],'client':('127.0.0.1',1),'server':('test',80)})
    async def ok(r): return Response('ok')
    class Redis:
        @staticmethod
        def from_url(*a,**k): return Redis()
        async def eval(self,*a): return [1,0]
    redis_mod=types.ModuleType('redis'); async_mod=types.ModuleType('redis.asyncio'); async_mod.Redis=Redis; redis_mod.asyncio=async_mod
    monkeypatch.setitem(sys.modules,'redis',redis_mod); monkeypatch.setitem(sys.modules,'redis.asyncio',async_mod)
    mw=RateLimitMiddleware(None,redis_url='redis://test')
    assert asyncio.run(mw.dispatch(request,ok)).status_code == 200
    class Deny(Redis):
        async def eval(self,*a): return [0,4]
    mw._redis=Deny()
    denied=asyncio.run(mw.dispatch(request,ok)); assert denied.status_code == 429 and denied.headers['Retry-After']=='4'
    class Broken(Redis):
        async def eval(self,*a): raise OSError('redis offline')
    mw._redis=Broken()
    unavailable=asyncio.run(mw.dispatch(request,ok)); assert unavailable.status_code == 503


def test_supabase_request_non_json_error_and_empty_success(monkeypatch):
    import httpx
    from app.integrations.supabase import SupabaseREST
    class Resp:
        status_code=400; content=b'bad';
        def json(self): raise ValueError('not json')
    monkeypatch.setattr(httpx,'request',lambda *a,**k:Resp())
    from app.core.config import settings
    monkeypatch.setattr(settings, 'SUPABASE_URL', 'https://example.supabase.co')
    monkeypatch.setattr(settings, 'SUPABASE_ANON_KEY', 'anon')
    client=SupabaseREST('jwt')
    with pytest.raises(HTTPException) as e: client.request('GET','items')
    assert e.value.status_code==400 and e.value.detail=='Supabase request failed'
    class Empty: status_code=204; content=b''
    monkeypatch.setattr(httpx,'request',lambda *a,**k:Empty())
    assert client.request('DELETE','items') == []


def test_security_malformed_password_hash_and_inactive_session():
    from app.auth.security import verify_password, current_user
    assert verify_password('pw','%%%not-base64%%%') is False
    class DB:
        def get(self, model, uid): return SimpleNamespace(id=uid,is_active=False,token_version=0)
    from fastapi.security import HTTPAuthorizationCredentials
    from app.auth.security import issue_token
    user=SimpleNamespace(id='inactive',email='inactive@example.test',token_version=0)
    token=issue_token(user)
    credentials=HTTPAuthorizationCredentials(scheme='Bearer',credentials=token)
    with pytest.raises(HTTPException) as e: current_user(credentials,DB())
    assert e.value.status_code==401


def test_budget_category_ownership_and_notification_pagination():
    from app.financial_modules import _owned_or_system_category, list_notifications
    user,db=ctx({'categories':[], 'notifications':[{'id':str(i),'user_id':UID,'read_at':None if i%2==0 else '2026-01-01'} for i in range(5)]})
    with pytest.raises(HTTPException) as e: _owned_or_system_category(db,UID,'foreign-category')
    assert e.value.status_code==400
    # No budgets/recurring payments/goals means generation is a no-op; paging is applied after fetch.
    result=list_notifications(False,2,2,(user,db))
    assert result['total_count']==5 and len(result['notifications'])==2 and result['page']==2
    unread=list_notifications(True,1,10,(user,db))
    assert unread['unread_count']==3


def test_phase11_receipt_parser_handles_unlabelled_amount_and_invalid_date():
    from app.phase11 import _parse_receipt
    result=_parse_receipt('Corner Store\n31-99-2026\nItem 10.00\nItem 25.50\nGST 2.00')
    assert result['merchant']=='Corner Store'
    assert result['date'] is None
    assert result['total']==25.5 and result['tax']==2.0


