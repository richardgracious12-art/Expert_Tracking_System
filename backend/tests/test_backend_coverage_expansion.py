"""Focused regression tests for previously uncovered backend branches.

These tests use deterministic in-memory Supabase responses; they never contact
an external Supabase project or mutate user data.
"""
from datetime import date, timedelta
from decimal import Decimal
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from pydantic import ValidationError


class FakeSupabase:
    def __init__(self, tables=None):
        self.tables = {k: list(v) for k, v in (tables or {}).items()}
        self.calls = []

    def select(self, table, params=None):
        self.calls.append(("select", table, params or {}))
        rows = list(self.tables.get(table, []))
        p = params or {}
        for key, value in p.items():
            if key in {"select", "order", "limit", "or"}:
                continue
            if key == "id" and value.startswith("eq."):
                rows = [r for r in rows if r.get("id") == value[3:]]
            elif key in {"user_id", "owner_id", "group_id", "type", "status", "account_id", "category_id", "refund_original_id", "read_at", "is_archived"}:
                if value == "is.null": rows = [r for r in rows if r.get(key) is None]
                elif value.startswith("eq."):
                    expected = value[3:]
                    rows = [r for r in rows if str(r.get(key)).lower() == expected.lower()]
                elif value.startswith("in.("):
                    allowed = value[4:-1].split(",")
                    rows = [r for r in rows if str(r.get(key)) in allowed]
            elif key == "date":
                if value.startswith("gte."): rows = [r for r in rows if r.get("date", "") >= value[4:]]
                elif value.startswith("eq."): rows = [r for r in rows if r.get("date") == value[3:]]
        if p.get("limit"):
            rows = rows[:int(p["limit"])]
        return rows

    def insert(self, table, payload):
        self.calls.append(("insert", table, payload))
        rows = payload if isinstance(payload, list) else [payload]
        for row in rows:
            row.setdefault("id", f"test-{len(self.tables.get(table, [])) + 1}")
        self.tables.setdefault(table, []).extend(rows)
        return rows

    def update(self, table, params, payload):
        self.calls.append(("update", table, params, payload))
        rows = self.tables.get(table, [])
        updated = []
        for row in rows:
            if all((not v.startswith("eq.") or str(row.get(k)) == v[3:]) for k, v in params.items()):
                row.update(payload); updated.append(row)
        return updated

    def delete(self, table, params):
        self.calls.append(("delete", table, params))
        self.tables[table] = [r for r in self.tables.get(table, []) if not all(not v.startswith("eq.") or str(r.get(k)) == v[3:] for k, v in params.items())]
        return []


@pytest.fixture
def ctx():
    return (SimpleNamespace(id="user-1", access_token="user-token"), FakeSupabase())


def test_transaction_input_validation_and_output_mapping():
    from app.transactions.router import TransactionIn, _out
    with pytest.raises(ValidationError):
        TransactionIn(amount="10", transaction_type="expense", date=date.today())
    with pytest.raises(ValidationError):
        TransactionIn(amount="10", transaction_type="transfer", date=date.today(), source_account_id="a")
    with pytest.raises(ValidationError):
        TransactionIn(amount="10", transaction_type="refund", date=date.today(), account_id="a")
    result = _out({"id":"t1", "type":"transfer", "description":"Transfer to Savings", "amount_minor":2500,
                   "date":"2026-12-01", "account_id":"a", "currency":"INR", "transfer_pair_id":"t2"},
                  {"id":"t2", "account_id":"b"})
    assert result["amount"] == Decimal("25.00")
    assert result["source_account_id"] == "a"
    assert result["dest_account_id"] == "b"


def test_transaction_create_expense_success_and_account_currency_rejection(ctx):
    from app.transactions.router import TransactionIn, create_transaction
    user, db = ctx
    db.tables["accounts"] = [{"id":"a1", "user_id":"user-1", "name":"Wallet", "type":"cash", "currency":"INR", "is_archived":False}]
    payload = TransactionIn(description="Lunch", amount="125.50", transaction_type="expense", date=date.today(), account_id="a1")
    result = create_transaction(payload, ctx)
    assert result["amount"] == Decimal("125.50")
    assert db.tables["transactions"][0]["amount_minor"] == 12550
    mismatch = payload.model_copy(update={"currency":"USD"})
    with pytest.raises(HTTPException) as exc:
        create_transaction(mismatch, ctx)
    assert exc.value.status_code == 400


def test_transaction_create_rejects_future_date_and_missing_account(ctx):
    from app.transactions.router import TransactionIn, create_transaction
    with pytest.raises(HTTPException) as exc:
        create_transaction(TransactionIn(amount="1", transaction_type="expense", date=date.today()+timedelta(days=1), account_id="a"), ctx)
    assert exc.value.status_code == 400
    with pytest.raises(HTTPException) as exc:
        create_transaction(TransactionIn(amount="1", transaction_type="expense", date=date.today(), account_id="missing"), ctx)
    assert exc.value.status_code == 404


def test_transaction_list_filters_pagination_and_transfer_pair_mapping(ctx):
    from app.transactions.router import list_transactions
    user, db = ctx
    db.tables["transactions"] = [
        {"id":"e1", "user_id":user.id, "type":"expense", "amount_minor":1000, "date":"2026-12-01", "account_id":"a", "currency":"INR", "description":"Tea", "category_id":"c1"},
        {"id":"out", "user_id":user.id, "type":"transfer", "amount_minor":2000, "date":"2026-12-02", "account_id":"a", "currency":"INR", "description":"Transfer to Bank", "transfer_pair_id":"in"},
        {"id":"in", "user_id":user.id, "type":"transfer", "amount_minor":2000, "date":"2026-12-02", "account_id":"b", "currency":"INR", "description":"Transfer from Wallet", "transfer_pair_id":"out"},
    ]
    db.tables["transactions"][0]["transfer_pair_id"] = None
    db.tables["categories"] = [{"id":"c1", "name":"Food"}]
    result = list_transactions(page=1, per_page=20, transaction_type=None, account_id=None, category_id=None,
        search=None, start_date=None, end_date=None, min_amount=Decimal("5"), max_amount=Decimal("30"),
        sort_by="category", sort_direction="asc", ctx=ctx)
    assert result["total_count"] == 2
    assert len(result["transactions"]) == 2


def test_transaction_get_update_and_delete_error_paths(ctx):
    from app.transactions.router import get_transaction, update_transaction, delete_transaction, TransactionPatch
    user, db = ctx
    with pytest.raises(HTTPException): get_transaction("missing", ctx)
    db.tables["transactions"] = [{"id":"x", "user_id":user.id, "type":"transfer", "description":"Transfer to B", "amount_minor":100,
        "date":"2026-12-01", "account_id":"a", "currency":"INR", "transfer_pair_id":None}]
    with pytest.raises(HTTPException) as exc: update_transaction("x", TransactionPatch(description="new"), ctx)
    assert exc.value.status_code == 400
    with pytest.raises(HTTPException): delete_transaction("missing", ctx)


def test_report_category_totals_nets_refunds_and_uncategorized(ctx):
    from app.reports.category_totals import category_totals
    user, db = ctx
    db.tables["transactions"] = [
        {"id":"e", "user_id":user.id, "type":"expense", "category_id":"food", "amount_minor":5000, "date":"2026-12-01"},
        {"id":"r", "user_id":user.id, "type":"refund", "category_id":None, "refund_original_id":"e", "amount_minor":1000, "date":"2026-12-02"},
        {"id":"u", "user_id":user.id, "type":"expense", "category_id":None, "amount_minor":200, "date":"2026-12-02"},
    ]
    db.tables["categories"] = [{"id":"food", "name":"Food"}]
    result = category_totals(None, None, ctx)
    food = next(x for x in result["categories"] if x["category_id"] == "food")
    assert food["expense"] == Decimal("50.00")
    assert food["refund"] == Decimal("10.00")
    assert food["net_expense"] == Decimal("40.00")
    assert any(x["category_name"] == "Uncategorized" for x in result["categories"])


def test_phase11_voice_parse_and_duplicate_detection(ctx):
    from app.phase11 import VoiceParseIn, DuplicateCheckIn, parse_voice_expense, check_duplicate
    user, db = ctx
    db.tables["categories"] = [{"id":"food", "name":"Food", "type":"expense"}]
    parsed = parse_voice_expense(VoiceParseIn(transcript="I spent 250 rupees on lunch at Cafe today"), ctx)
    assert parsed["amount"] == 250
    assert parsed["transaction_type"] == "expense"
    assert parsed["category_id"] == "food"
    assert parsed["merchant"] == "Cafe"
    db.tables["transactions"] = [{"id":"t1", "user_id":user.id, "date":"2026-12-24", "amount_minor":25000,
        "type":"expense", "description":"Lunch", "merchant":"Cafe"}]
    duplicate = check_duplicate(DuplicateCheckIn(amount="250", date=date(2026,12,24), description=" lunch "), ctx)
    assert duplicate["possible_duplicate"] is True
    assert len(duplicate["matches"]) == 1


def test_phase11_voice_rejects_unrecognized_amount(ctx):
    from app.phase11 import VoiceParseIn, parse_voice_expense
    with pytest.raises(HTTPException) as exc:
        parse_voice_expense(VoiceParseIn(transcript="I bought lunch yesterday"), ctx)
    assert exc.value.status_code == 422


def test_phase11_receipt_scan_not_found_and_invalid_path(ctx):
    from app.phase11 import scan_receipt
    user, db = ctx
    with pytest.raises(HTTPException) as exc: scan_receipt("missing", ctx)
    assert exc.value.status_code == 404
    db.tables["receipts"] = [{"id":"r1", "user_id":user.id, "file_path":"other-user/receipt.jpg", "mime_type":"image/jpeg"}]
    with pytest.raises(HTTPException) as exc: scan_receipt("r1", ctx)
    assert exc.value.status_code == 403


def test_advanced_scenario_decimal_math_and_currency_identity(ctx):
    from app.advanced.router import ScenarioIn, scenario, CurrencyIn, currency_convert
    result = scenario(ScenarioIn(monthly_income="50000", monthly_expenses="30000", income_change_pct="10", expense_change_pct="5", months=6, one_time_savings="1000"), ctx)
    assert result["monthly_surplus"] == "23500.00"
    assert result["projected_savings"] == "142000.00"
    converted = currency_convert(CurrencyIn(amount="12.50", source="INR", target="INR"), ctx)
    assert converted["converted_amount"] == "12.50"
    assert converted["provider"] == "identity"


def test_advanced_health_score_mixed_currency_and_empty_data(ctx):
    from app.advanced.router import financial_health
    user, db = ctx
    empty = financial_health(ctx)
    assert empty["score"] is None
    assert empty["label"] == "Insufficient comparable data"
    db.tables["accounts"] = [{"currency":"INR", "balance_minor":1000, "is_archived":False},
                              {"currency":"USD", "balance_minor":1000, "is_archived":False}]
    mixed = financial_health(ctx)
    assert mixed["score"] is None
    assert mixed["currency"] is None


def test_advanced_shared_expense_splits_remainder_and_rejects_non_member(ctx):
    from app.advanced.router import SharedExpenseIn, create_shared_expense
    user, db = ctx
    db.tables["shared_expense_groups"] = [{"id":"g1", "owner_id":user.id, "currency":"INR"}]
    db.tables["shared_expense_members"] = [{"group_id":"g1", "user_id":"u2"}]
    data = SharedExpenseIn(description="Dinner", amount="10.00", paid_by=user.id, split_user_ids=[user.id,"u2","u3"] , currency="INR")
    with pytest.raises(HTTPException): create_shared_expense("g1", data, ctx)
    valid = data.model_copy(update={"split_user_ids":[user.id,"u2"]})
    result = create_shared_expense("g1", valid, ctx)
    assert sum(x["share_minor"] for x in result["splits"]) == 1000
    assert len(result["splits"]) == 2


def test_advanced_ml_explanation_reconciliation(ctx):
    from app.advanced.router import ExplainIn, explain
    result = explain(ExplainIn(features={"income":2.0,"spending":-1.0}, baseline=10, prediction=11,
                               feature_labels={"income":"Income"}), ctx)
    assert result["contributions"][0]["feature"] == "Income"
    with pytest.raises(HTTPException) as exc:
        explain(ExplainIn(features={"x":10}, baseline=0, prediction=2), ctx)
    assert exc.value.status_code == 422


def test_financial_module_periods_budget_spending_and_money_output(ctx):
    from app.financial_modules import _period_end, _budget_spent, _money_out
    start = date(2026, 2, 1)
    assert _period_end(start, "monthly", None) == date(2026, 2, 28)
    assert _period_end(start, "weekly", None) == date(2026, 2, 7)
    assert _period_end(start, "daily", None) == start
    assert _period_end(start, "yearly", None) == date(2026, 12, 31)
    user, db = ctx
    db.tables["transactions"] = [
        {"user_id":user.id,"amount_minor":10000,"type":"expense","date":"2026-02-05","category_id":"food"},
        {"user_id":user.id,"amount_minor":2500,"type":"refund","date":"2026-02-06","category_id":"food"},
        {"user_id":user.id,"amount_minor":5000,"type":"expense","date":"2026-03-01","category_id":"food"},
    ]
    spent = _budget_spent(db, user.id, {"category_id":"food"}, start, date(2026,2,28))
    assert spent == 7500
    assert _money_out({"amount_minor":1234}, [("amount_minor","amount")])["amount"] == Decimal("12.34")


def test_auth_password_hash_token_roundtrip_and_rejections(monkeypatch):
    from app.auth.security import hash_password, verify_password, issue_token, decode_token
    from app.core.config import settings
    monkeypatch.setattr(settings, "SECRET_KEY", "unit-test-secret-that-is-long-enough")
    monkeypatch.setattr(settings, "APP_ENV", "development")
    hashed = hash_password("correct horse battery staple")
    assert verify_password("correct horse battery staple", hashed)
    assert not verify_password("wrong", hashed)
    assert not verify_password("wrong", "not-a-valid-hash")
    user = SimpleNamespace(id="user-1", email="user@example.com", token_version=2)
    token = issue_token(user)
    assert decode_token(token)["sub"] == "user-1"
    with pytest.raises(HTTPException): decode_token(token, expected_type="refresh")
    with pytest.raises(HTTPException): decode_token("not.a.jwt")
    expired = issue_token(user, lifetime=-1)
    with pytest.raises(HTTPException): decode_token(expired)


def test_auth_production_secret_validation(monkeypatch):
    from app.auth.security import _secret
    from app.core.config import settings
    monkeypatch.setattr(settings, "APP_ENV", "production")
    monkeypatch.setattr(settings, "SECRET_KEY", "LOCAL-ONLY-short")
    with pytest.raises(RuntimeError): _secret()


def test_budget_create_list_update_and_ownership(ctx):
    from app.financial_modules import BudgetIn, BudgetPatch, create_budget, list_budgets, update_budget, _owned
    user, db = ctx
    created = create_budget(BudgetIn(name="Food", amount="1000", start_date=date(2026,12,1), warning_thresholds=[50,80]), ctx)
    assert created["amount"] == Decimal("1000.00")
    db.tables["transactions"] = [{"user_id":user.id,"type":"expense","amount_minor":25000,"date":"2026-12-05","category_id":None}]
    listed = list_budgets(ctx)
    assert listed["budgets"][0]["spent"] == Decimal("250.00")
    updated = update_budget(created["id"], BudgetPatch(amount="1200"), ctx)
    assert updated["amount"] == Decimal("1200.00")
    with pytest.raises(HTTPException): _owned(db, "budgets", "not-owned", user.id)


def test_budget_rejects_bad_thresholds_and_date_order(ctx):
    from app.financial_modules import BudgetIn, create_budget
    with pytest.raises(HTTPException) as exc:
        create_budget(BudgetIn(amount="100", start_date=date(2026,12,10), end_date=date(2026,12,1), warning_thresholds=[50]), ctx)
    assert exc.value.status_code == 422
    with pytest.raises(HTTPException) as exc:
        create_budget(BudgetIn(amount="100", start_date=date(2026,12,1), warning_thresholds=[50,50]), ctx)
    assert exc.value.status_code == 422


def test_goal_create_contribute_and_prevent_overfunding(ctx):
    from app.financial_modules import GoalIn, Contribution, create_goal, contribute_goal
    user, db = ctx
    created = create_goal(GoalIn(title="Trip", target_amount="500", current_amount="100"), ctx)
    assert created["target_amount"] == Decimal("500.00")
    updated = contribute_goal(created["id"], Contribution(amount="50"), ctx)
    assert updated["current_amount"] == Decimal("150.00")
    with pytest.raises(HTTPException) as exc:
        contribute_goal(created["id"], Contribution(amount="400"), ctx)
    assert exc.value.status_code == 422


def test_goal_listing_progress_and_completion(ctx):
    from app.financial_modules import list_goals
    user, db = ctx
    db.tables["goals"] = [{"id":"g","user_id":user.id,"title":"Emergency","target_amount_minor":10000,
        "current_amount_minor":10000,"target_date":None,"currency":"INR"}]
    result = list_goals(ctx)["goals"][0]
    assert result["is_completed"] is True
    assert result["progress_percentage"] == 100
    assert result["remaining"] == Decimal("0.00")


def test_recurring_create_list_and_update(ctx):
    from app.financial_modules import RecurringIn, RecurringPatch, create_recurring, list_recurring, update_recurring
    created = create_recurring(RecurringIn(merchant="Rent", amount="8000", frequency="monthly", day_of_month=1,
        start_date=date(2026,1,1), next_expected_date=date(2027,1,1)), ctx)
    assert created["amount"] == Decimal("8000.00")
    assert list_recurring(ctx)["recurring_payments"][0]["merchant"] == "Rent"
    updated = update_recurring(created["id"], RecurringPatch(amount="8500"), ctx)
    assert updated["amount"] == Decimal("8500.00")


def test_receipt_create_update_and_reject_cross_user_path(ctx):
    from app.financial_modules import ReceiptIn, ReceiptPatch, create_receipt, update_receipt
    user, db = ctx
    with pytest.raises(HTTPException) as exc:
        create_receipt(ReceiptIn(file_path="another-user/r.jpg", file_size=100, mime_type="image/jpeg"), ctx)
    assert exc.value.status_code == 422
    created = create_receipt(ReceiptIn(file_path=f"{user.id}/r.jpg", file_size=100, mime_type="image/jpeg"), ctx)
    assert created["status"] == "processing"
    updated = update_receipt(created["id"], ReceiptPatch(extracted_total="125.50", status="completed"), ctx)
    assert updated["extracted_total"] == Decimal("125.50")


def test_notification_generation_is_idempotent(ctx):
    from app.financial_modules import _generate_financial_notifications
    user, db = ctx
    today = date.today()
    db.tables["budgets"] = [{"id":"b1","user_id":user.id,"name":"Food","amount_minor":10000,
        "start_date":today.isoformat(),"end_date":today.isoformat(),"period":"custom","warning_thresholds":[50]}]
    db.tables["transactions"] = [{"user_id":user.id,"type":"expense","amount_minor":6000,"date":today.isoformat(),"category_id":None}]
    db.tables["recurring_payments"] = []
    db.tables["goals"] = []
    _generate_financial_notifications(db, user.id)
    assert len(db.tables["notifications"]) == 1
    _generate_financial_notifications(db, user.id)
    assert len(db.tables["notifications"]) == 1


def test_transaction_transfer_creates_linked_debit_and_credit(ctx):
    from app.transactions.router import TransactionIn, create_transaction
    user, db = ctx
    db.tables["accounts"] = [
        {"id":"checking","user_id":user.id,"name":"Checking","type":"bank","currency":"INR","is_archived":False},
        {"id":"savings","user_id":user.id,"name":"Savings","type":"bank","currency":"INR","is_archived":False},
    ]
    data = TransactionIn(description="Monthly saving", amount="200", transaction_type="transfer", date=date.today(),
                         currency="INR", source_account_id="checking", dest_account_id="savings")
    result = create_transaction(data, ctx)
    assert result["transaction_type"] == "transfer"
    assert result["source_account_id"] == "checking"
    assert result["dest_account_id"] == "savings"
    assert len(db.tables["transactions"]) == 2


def test_transaction_transfer_rejects_currency_mismatch(ctx):
    from app.transactions.router import TransactionIn, create_transaction
    user, db = ctx
    db.tables["accounts"] = [
        {"id":"a","user_id":user.id,"name":"A","currency":"INR","is_archived":False},
        {"id":"b","user_id":user.id,"name":"B","currency":"USD","is_archived":False},
    ]
    data = TransactionIn(amount="20", transaction_type="transfer", date=date.today(), currency="INR", source_account_id="a", dest_account_id="b")
    with pytest.raises(HTTPException) as exc: create_transaction(data, ctx)
    assert exc.value.status_code == 400


def test_transaction_balance_and_refund_protection(ctx):
    from app.transactions.router import balances, delete_transaction
    user, db = ctx
    db.tables["accounts"] = [{"id":"a","user_id":user.id,"name":"Wallet","currency":"INR","balance_minor":10000,"is_archived":False}]
    db.tables["transactions"] = [
        {"id":"i","user_id":user.id,"type":"income","amount_minor":5000,"date":"2026-12-01","account_id":"a","currency":"INR"},
        {"id":"e","user_id":user.id,"type":"expense","amount_minor":2000,"date":"2026-12-02","account_id":"a","currency":"INR"},
        {"id":"r","user_id":user.id,"type":"refund","amount_minor":500,"date":"2026-12-03","account_id":"a","currency":"INR"},
    ]
    result = balances(ctx)
    assert result["accounts"][0]["balance"] == Decimal("135.00")
    db.tables["transactions"].append({"id":"refund-child","user_id":user.id,"type":"refund","refund_original_id":"e","amount_minor":100,"account_id":"a"})
    with pytest.raises(HTTPException) as exc: delete_transaction("e", ctx)
    assert exc.value.status_code == 409


def test_phase11_receipt_scan_extracts_and_persists(monkeypatch, ctx):
    from app import phase11
    user, db = ctx
    db.tables["receipts"] = [{"id":"r1","user_id":user.id,"file_path":f"{user.id}/receipt.jpg","mime_type":"image/jpeg","status":"processing"}]
    monkeypatch.setattr(phase11.settings, "SUPABASE_URL", "https://unit.supabase.co")
    monkeypatch.setattr(phase11.settings, "SUPABASE_ANON_KEY", "public-test-key")
    monkeypatch.setattr(phase11.httpx, "get", lambda *a, **k: SimpleNamespace(status_code=200, content=b"image-bytes"))
    monkeypatch.setattr(phase11, "_extract_text", lambda content, mime: ("SHOP\nGrand Total 125.00", "test-ocr"))
    result = phase11.scan_receipt("r1", ctx)
    assert result["receipt"]["status"] == "completed"
    assert result["receipt"]["extracted_total"] == Decimal("125.00")
    assert result["raw_text"].startswith("SHOP")


def test_phase11_receipt_scan_rejects_unreadable_content(monkeypatch, ctx):
    from app import phase11
    user, db = ctx
    db.tables["receipts"] = [{"id":"r1","user_id":user.id,"file_path":f"{user.id}/receipt.jpg","mime_type":"image/jpeg","status":"processing"}]
    monkeypatch.setattr(phase11.settings, "SUPABASE_URL", "https://unit.supabase.co")
    monkeypatch.setattr(phase11.settings, "SUPABASE_ANON_KEY", "public-test-key")
    monkeypatch.setattr(phase11.httpx, "get", lambda *a, **k: SimpleNamespace(status_code=200, content=b"image-bytes"))
    monkeypatch.setattr(phase11, "_extract_text", lambda content, mime: ("   ", "test-ocr"))
    with pytest.raises(HTTPException) as exc: phase11.scan_receipt("r1", ctx)
    assert exc.value.status_code == 422
    assert db.tables["receipts"][0]["status"] == "failed"


def test_advanced_spending_clusters_insufficient_data(ctx):
    from app.advanced.router import spending_clusters
    result = spending_clusters(ctx)
    assert result["status"] == "insufficient_data"
    assert result["minimum_transactions"] == 30


def test_advanced_currency_provider_failure_is_safe(monkeypatch, ctx):
    from app import advanced
    from app.advanced.router import CurrencyIn, currency_convert
    monkeypatch.setattr(advanced.router.httpx, "get", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("network down")))
    with pytest.raises(HTTPException) as exc:
        currency_convert(CurrencyIn(amount="10", source="INR", target="USD"), ctx)
    assert exc.value.status_code == 502
    assert "no conversion was performed" in exc.value.detail


def test_transaction_transfer_uses_atomic_database_rpc_when_available(ctx):
    from app.transactions.router import TransactionIn, create_transaction
    user, _ = ctx

    class AtomicTransferClient:
        def __init__(self):
            self.rpc_calls = []
            self.insert_calls = []

        def select(self, table, params):
            if table == "accounts":
                account_id = params.get("id", "").removeprefix("eq.")
                return [{"id": account_id, "name": "Checking" if account_id == "a" else "Savings",
                         "currency": "INR", "is_archived": False}]
            return []

        def rpc(self, name, payload):
            self.rpc_calls.append((name, payload))
            source = {"id": "debit", "description": "Transfer to Savings", "type": "transfer",
                      "amount_minor": 2500, "date": date.today().isoformat(), "account_id": "a",
                      "currency": "INR", "transfer_pair_id": "credit"}
            destination = {"id": "credit", "description": "Transfer from Checking", "type": "transfer",
                           "amount_minor": 2500, "date": date.today().isoformat(), "account_id": "b",
                           "currency": "INR", "transfer_pair_id": "debit"}
            return {"source": source, "destination": destination}

        def insert(self, *args, **kwargs):
            self.insert_calls.append((args, kwargs))
            raise AssertionError("Atomic RPC path must not issue separate inserts")

    client = AtomicTransferClient()
    payload = TransactionIn(amount="25", transaction_type="transfer", date=date.today(), currency="INR",
                            source_account_id="a", dest_account_id="b")
    result = create_transaction(payload, (user, client))
    assert result["source_account_id"] == "a"
    assert result["dest_account_id"] == "b"
    assert len(client.rpc_calls) == 1
    assert client.rpc_calls[0][0] == "create_account_transfer"
    assert client.rpc_calls[0][1]["p_amount_minor"] == 2500
    assert client.insert_calls == []
