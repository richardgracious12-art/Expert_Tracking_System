"""Additional deterministic tests for remaining transaction and Phase 11 branches."""
from datetime import date, timedelta
from decimal import Decimal
from types import SimpleNamespace
import sys
import types
import pytest
from fastapi import HTTPException

from tests.test_backend_coverage_expansion import FakeSupabase

USER = "user-1"

def make_ctx(tables=None):
    return SimpleNamespace(id=USER, access_token="jwt"), FakeSupabase(tables or {})


def account(id, name, currency="INR"):
    return {"id": id, "user_id": USER, "name": name, "type": "cash", "currency": currency, "is_archived": False}


def test_transactions_transfer_success_and_failures(monkeypatch):
    from app.transactions import router as m
    ctx = make_ctx({"accounts": [account("a", "Wallet"), account("b", "Bank")]})
    payload = m.TransactionIn(amount="20", transaction_type="transfer", date=date.today(), source_account_id="a", dest_account_id="b")
    result = m.create_transaction(payload, ctx)
    assert result["source_account_id"] == "a" and result["dest_account_id"] == "b"

    class FailingDB(FakeSupabase):
        def insert(self, table, payload):
            if table == "transactions" and payload.get("description", "").startswith("Transfer from"):
                return []
            return super().insert(table, payload)
    user = SimpleNamespace(id=USER, access_token="jwt")
    db = FailingDB({"accounts": [account("a", "Wallet"), account("b", "Bank")]})
    with pytest.raises(HTTPException) as e:
        m.create_transaction(payload, (user, db))
    assert e.value.status_code == 502
    assert any(call[0] == "delete" for call in db.calls)


def test_transaction_category_refund_and_insert_failure():
    from app.transactions import router as m
    ctx = make_ctx({"accounts": [account("a", "Wallet")], "categories": [{"id":"food", "type":"expense"}]})
    base = dict(amount="10", transaction_type="expense", date=date.today(), account_id="a")
    with pytest.raises(HTTPException) as e:
        m.create_transaction(m.TransactionIn(**base, category_id="missing"), ctx)
    assert e.value.status_code == 400
    with pytest.raises(HTTPException) as e:
        m.create_transaction(m.TransactionIn(**base, category_id="food"), (ctx[0], FakeSupabase({"accounts":[account("a","Wallet")],"categories":[{"id":"food","type":"income"}]})))
    assert e.value.status_code == 400

    original = {"id":"orig", "user_id":USER, "account_id":"a", "currency":"INR", "type":"expense", "amount_minor":5000, "category_id":"food"}
    db = FakeSupabase({"accounts":[account("a","Wallet")], "transactions":[original]})
    refund = m.TransactionIn(amount="20", transaction_type="refund", date=date.today(), account_id="a", original_transaction_id="orig")
    created = m.create_transaction(refund, (ctx[0], db))
    assert created["original_transaction_id"] == "orig"
    assert db.tables["transactions"][-1]["category_id"] == "food"

    class EmptyInsert(FakeSupabase):
        def insert(self, table, payload): return []
    with pytest.raises(HTTPException) as e:
        m.create_transaction(m.TransactionIn(**base), (ctx[0], EmptyInsert({"accounts":[account("a","Wallet")]})))
    assert e.value.status_code == 502


def test_transaction_refund_validation_and_update_delete_paths():
    from app.transactions import router as m
    user = SimpleNamespace(id=USER, access_token="jwt")
    orig = {"id":"orig", "user_id":USER, "account_id":"a", "currency":"INR", "type":"expense", "amount_minor":5000, "category_id":"food", "date":date.today().isoformat(), "description":"Original", "merchant":None, "payment_method":None}
    ctx = (user, FakeSupabase({"accounts":[account("a","Wallet")], "transactions":[orig]}))
    bad_refund = m.TransactionIn(amount="10", transaction_type="refund", date=date.today(), account_id="a", original_transaction_id="not-mine")
    with pytest.raises(HTTPException): m.create_transaction(bad_refund, ctx)
    mismatch = m.TransactionIn(amount="10", transaction_type="refund", date=date.today(), account_id="other", original_transaction_id="orig")
    with pytest.raises(HTTPException): m.create_transaction(mismatch, ctx)

    db = FakeSupabase({"transactions":[{**orig, "type":"expense"}]})
    ctx2=(user,db)
    with pytest.raises(HTTPException): m.update_transaction("orig", m.TransactionPatch(), ctx2)
    with pytest.raises(HTTPException): m.update_transaction("orig", m.TransactionPatch(date=date.today()+timedelta(days=1)), ctx2)
    assert m.update_transaction("orig", m.TransactionPatch(description="Updated"), ctx2)["description"] == "Updated"
    db.tables["transactions"].append({"id":"refund","user_id":USER,"refund_original_id":"orig","type":"refund","amount_minor":100})
    with pytest.raises(HTTPException): m.delete_transaction("orig", ctx2)
    db.tables["transactions"]=[{**orig,"type":"income"}]
    m.delete_transaction("orig",ctx2)
    assert db.tables["transactions"] == []


def test_transaction_balances_and_list_pair_fallback():
    from app.transactions import router as m
    user=SimpleNamespace(id=USER,access_token="jwt")
    db=FakeSupabase({
      "accounts":[{**account("a","Wallet"),"balance_minor":10000}],
      "transactions":[
        {"id":"i","user_id":USER,"account_id":"a","type":"income","amount_minor":2000,"date":"2026-01-01","currency":"INR"},
        {"id":"e","user_id":USER,"account_id":"a","type":"expense","amount_minor":1000,"date":"2026-01-02","currency":"INR"},
        {"id":"t","user_id":USER,"account_id":"a","type":"transfer","description":"Transfer to Bank","amount_minor":500,"date":"2026-01-03","currency":"INR","transfer_pair_id":"missing"},
      ]})
    assert m.balances((user,db))["accounts"][0]["balance"] == Decimal("105.00")
    listed=m.list_transactions(page=1,per_page=1,transaction_type=None,account_id=None,category_id=None,search=None,start_date=None,end_date=None,min_amount=None,max_amount=None,sort_by="date",sort_direction="desc",ctx=(user,db))
    assert listed["total_count"] == 3


def test_phase11_receipt_parser_date_amount_and_tax_cases():
    from app.phase11 import _parse_receipt
    parsed=_parse_receipt("TAX INVOICE\nCafe Corner\nDate: 24/12/2026\nCGST INR 5.00\nGrand Total INR 105.00")
    assert parsed["merchant"] == "Cafe Corner"
    assert parsed["date"] == "2026-12-24"
    assert parsed["total"] == 105.0 and parsed["tax"] == 5.0
    assert _parse_receipt("Receipt\nNo amount here")["total"] is None
    assert _parse_receipt("Shop\nTotal INR 0.00")["total"] is None


def test_phase11_voice_more_branches():
    from app.phase11 import parse_voice_expense, VoiceParseIn
    user=SimpleNamespace(id=USER)
    db=FakeSupabase({"categories":[{"id":"food","name":"Food","type":"expense"},{"id":"salary","name":"Salary","type":"income"}]})
    day_before=parse_voice_expense(VoiceParseIn(transcript="spent 1,250 on dinner day before yesterday"),(user,db))
    assert day_before["amount"] == 1250 and day_before["date"] == (date.today()-timedelta(days=2)).isoformat()
    income=parse_voice_expense(VoiceParseIn(transcript="received 500 salary from Acme today"),(user,db))
    assert income["transaction_type"] == "income" and income["category_id"] == "salary"
    with pytest.raises(HTTPException):
        parse_voice_expense(VoiceParseIn(transcript="spent 0 rupees today"),(user,db))


def test_phase11_extract_text_image_and_pdf(monkeypatch):
    from app.phase11 import _extract_text
    class ImageObj:
        def convert(self, mode): return self
    class ImageModule:
        @staticmethod
        def open(stream): return ImageObj()
    monkeypatch.setitem(sys.modules,"PIL",types.ModuleType("PIL"))
    monkeypatch.setitem(sys.modules,"PIL.Image",ImageModule)
    tess=types.ModuleType("pytesseract")
    tess.image_to_string=lambda image:"Cafe\nTotal INR 10.00"
    monkeypatch.setitem(sys.modules,"pytesseract",tess)
    assert _extract_text(b"image","image/png")[0].startswith("Cafe")

    class Page:
        def extract_text(self): return "Searchable receipt"
    class Reader:
        def __init__(self, stream): self.pages=[Page()]
    pdf=types.ModuleType("pypdf"); pdf.PdfReader=Reader
    monkeypatch.setitem(sys.modules,"pypdf",pdf)
    assert _extract_text(b"pdf","application/pdf")[0] == "Searchable receipt"


def test_phase11_scan_receipt_storage_failures_and_success(monkeypatch):
    from app.phase11 import scan_receipt
    from app.core.config import settings
    user=SimpleNamespace(id=USER,access_token="jwt")
    receipt={"id":"r","user_id":USER,"file_path":f"{USER}/receipt.jpg","mime_type":"image/jpeg"}
    monkeypatch.setattr(settings,"SUPABASE_URL","https://example.supabase.co/")
    monkeypatch.setattr(settings,"SUPABASE_ANON_KEY","anon")
    class Response:
        status_code=200
        content=b"image"
    monkeypatch.setattr("app.phase11.httpx.get",lambda *a,**k:Response())
    monkeypatch.setattr("app.phase11._extract_text",lambda *a:("Cafe\nDate: 2026-12-24\nGrand Total INR 12.00","test"))
    db=FakeSupabase({"receipts":[receipt]})
    result=scan_receipt("r",(user,db))
    assert result["receipt"]["extracted_total"] == Decimal("12.00")

    class ErrorResponse:
        status_code=503
        content=b""
    monkeypatch.setattr("app.phase11.httpx.get",lambda *a,**k:ErrorResponse())
    with pytest.raises(HTTPException) as e: scan_receipt("r",(user,FakeSupabase({"receipts":[receipt]})))
    assert e.value.status_code == 502

    def raise_http(*a): raise HTTPException(422,"bad OCR")
    monkeypatch.setattr("app.phase11.httpx.get",lambda *a,**k:Response())
    monkeypatch.setattr("app.phase11._extract_text",raise_http)
    failed_db=FakeSupabase({"receipts":[receipt]})
    with pytest.raises(HTTPException): scan_receipt("r",(user,failed_db))
    assert any(call[0]=="update" and call[3].get("status")=="failed" for call in failed_db.calls)


def test_financial_module_period_budget_and_goal_edge_cases():
    from app import financial_modules as m
    today=date.today()
    assert m._period_end(today,"daily",None)==today
    assert m._period_end(today,"weekly",None)==today+timedelta(days=6)
    assert m._period_end(today,"monthly",None).month != 0
    assert m._period_end(today,"quarterly",None)==today+timedelta(days=89)
    assert m._period_end(today,"yearly",None)==today.replace(month=12,day=31)
    with pytest.raises(ValueError, match="Unsupported budget period: unknown"):
        m._period_end(today,"unknown",None)

    user=SimpleNamespace(id=USER)
    budget={"id":"b","user_id":USER,"name":"Food","amount_minor":10000,"period":"monthly","start_date":today.replace(day=1).isoformat(),"end_date":None,"warning_thresholds":[50,80],"category_id":None}
    db=FakeSupabase({"budgets":[budget],"transactions":[{"user_id":USER,"date":today.isoformat(),"type":"expense","amount_minor":9000,"category_id":None}]})
    listed=m.list_budgets((user,db))["budgets"][0]
    assert listed["percentage"] == 90 and listed["triggered_thresholds"] == [50,80]
    with pytest.raises(HTTPException):
        m.create_budget(m.BudgetIn(name="Bad",amount=10,period="monthly",start_date=today,end_date=today-timedelta(days=1)),(user,db))

    goal={"id":"g","user_id":USER,"title":"Trip","target_amount_minor":10000,"current_amount_minor":2000,"target_date":(today+timedelta(days=60)).isoformat(),"account_id":None}
    db2=FakeSupabase({"goals":[goal]})
    with pytest.raises(HTTPException): m.update_goal("g",m.GoalPatch(current_amount=200), (user,db2))
    updated=m.update_goal("g",m.GoalPatch(current_amount=30), (user,db2))
    assert updated["current_amount"] == Decimal("30.00")
    with pytest.raises(HTTPException): m.contribute_goal("g",m.Contribution(amount=100),(user,db2))


def test_financial_notifications_due_and_goal_completion():
    from app.financial_modules import _generate_financial_notifications
    today=date.today(); user=SimpleNamespace(id=USER)
    tables={
      "notifications":[],
      "budgets":[{"id":"b","user_id":USER,"start_date":today.replace(day=1).isoformat(),"end_date":None,"period":"monthly","amount_minor":1000,"warning_thresholds":[50,100],"name":"Food","category_id":None}],
      "transactions":[{"user_id":USER,"date":today.isoformat(),"type":"expense","amount_minor":1200,"category_id":None}],
      "recurring_payments":[{"id":"r","user_id":USER,"next_expected_date":today.isoformat(),"merchant":"Internet","amount_minor":500,"status":"active"}],
      "goals":[{"id":"g","user_id":USER,"current_amount_minor":1000,"target_amount_minor":1000,"title":"Emergency fund"}],
    }
    db=FakeSupabase(tables)
    _generate_financial_notifications(db,USER)
    assert len(db.tables["notifications"]) >= 3
    first=len(db.tables["notifications"])
    _generate_financial_notifications(db,USER)
    assert len(db.tables["notifications"]) == first


def test_refund_uses_atomic_database_rpc_when_available():
    from app.transactions import router as m

    class RpcDB(FakeSupabase):
        def __init__(self, tables=None):
            super().__init__(tables)
            self.rpc_calls = []

        def rpc(self, function_name, payload):
            self.rpc_calls.append((function_name, payload))
            return {"id": "refund-1", "user_id": USER, "account_id": "a",
                    "amount_minor": payload["p_amount_minor"], "currency": "INR",
                    "type": "refund", "date": payload["p_transaction_date"],
                    "refund_original_id": payload["p_original_transaction_id"]}

    original = {"id": "expense-1", "user_id": USER, "account_id": "a",
                "currency": "INR", "type": "expense", "amount_minor": 5000,
                "category_id": "food"}
    db = RpcDB({"accounts": [account("a", "Wallet")], "transactions": [original]})
    payload = m.TransactionIn(amount="20", transaction_type="refund", date=date.today(),
                              account_id="a", original_transaction_id="expense-1")

    result = m.create_transaction(payload, (SimpleNamespace(id=USER), db))

    assert result["original_transaction_id"] == "expense-1"
    assert len(db.rpc_calls) == 1
    name, args = db.rpc_calls[0]
    assert name == "create_expense_refund"
    assert args["p_amount_minor"] == 2000
    assert args["p_category_id"] == "food"
    assert not any(call[0] == "insert" and call[1] == "transactions" for call in db.calls)
