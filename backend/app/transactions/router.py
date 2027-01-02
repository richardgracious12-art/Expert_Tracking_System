from datetime import date as Date
import base64
import json
from decimal import Decimal
from uuid import uuid4
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, model_validator
from app.integrations.supabase import get_supabase_context, money_to_minor, minor_to_money
from app.services.account_balances import calculate_account_balances
from app.services.transaction_presenter import serialize_transaction
from app.services.transaction_queries import build_transaction_query_params, shape_transaction_page

router = APIRouter(prefix="/transactions", tags=["transactions"])

class TransactionIn(BaseModel):
    description: str = Field(default="", max_length=500)
    amount: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    transaction_type: str = Field(pattern="^(income|expense|transfer|refund)$")
    date: Date
    account_id: str | None = None
    category_id: str | None = None
    currency: str = Field(default="INR", pattern="^[A-Z]{3}$")
    merchant: str | None = Field(default=None, max_length=200)
    payment_method: str | None = Field(default=None, max_length=50)
    source_account_id: str | None = None
    dest_account_id: str | None = None
    original_transaction_id: str | None = None
    @model_validator(mode="after")
    def validate_kind(self):
        if self.transaction_type == "transfer":
            if not self.source_account_id or not self.dest_account_id: raise ValueError("Transfers require source_account_id and dest_account_id")
            if self.source_account_id == self.dest_account_id: raise ValueError("Transfer accounts must differ")
        elif not self.account_id: raise ValueError("account_id is required")
        if self.transaction_type == "refund" and not self.original_transaction_id: raise ValueError("Refunds require original_transaction_id")
        return self

class TransactionPatch(BaseModel):
    description: str | None = Field(default=None, max_length=500)
    amount: Decimal | None = Field(default=None, gt=0, max_digits=14, decimal_places=2)
    date: Date | None = None
    category_id: str | None = None
    merchant: str | None = None
    payment_method: str | None = None


def _account(client, user_id, account_id):
    rows = client.select("accounts", {"select": "id,name,type,currency,is_archived", "id": f"eq.{account_id}", "user_id": f"eq.{user_id}", "is_archived": "eq.false", "limit": "1"})
    if not rows: raise HTTPException(404, "Account not found or unavailable")
    return rows[0]

def _out(row, pair=None):
    return serialize_transaction(row, pair)


def _encode_transaction_cursor(row):
    """Opaque keyset cursor; ID is the unique final ordering tie-breaker."""
    payload = {"date": row["date"], "created_at": row["created_at"], "id": row["id"]}
    raw = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _decode_transaction_cursor(cursor):
    try:
        padded = cursor + "=" * (-len(cursor) % 4)
        value = json.loads(base64.urlsafe_b64decode(padded).decode("utf-8"))
        if not all(isinstance(value.get(key), str) and value[key] for key in ("date", "created_at", "id")):
            raise ValueError
        return value
    except Exception as exc:
        raise HTTPException(422, "Invalid transaction cursor") from exc

def _transactions(client, user_id, params=None):
    query = {"select": "*", "user_id": f"eq.{user_id}", "order": "date.desc,created_at.desc"}
    query.update(params or {})
    return client.select("transactions", query)

@router.post("/", status_code=201)
def create_transaction(data: TransactionIn, ctx=Depends(get_supabase_context)):
    user, client = ctx
    if data.date > Date.today(): raise HTTPException(400, "Transaction date cannot be in the future")
    amount_minor = money_to_minor(data.amount)
    if data.transaction_type == "transfer":
        source = _account(client, user.id, data.source_account_id)
        dest = _account(client, user.id, data.dest_account_id)
        if source["currency"] != dest["currency"] or source["currency"] != data.currency: raise HTTPException(400, "Transfer accounts and transaction must use the same currency")
        # Production SupabaseREST exposes RPC so both ledger legs are committed
        # by one PostgreSQL transaction. The fallback keeps lightweight test
        # doubles and older adapters usable; it is not used by the production client.
        if hasattr(client, "rpc"):
            result = client.rpc("create_account_transfer", {
                "p_source_account_id": source["id"],
                "p_destination_account_id": dest["id"],
                "p_amount_minor": amount_minor,
                "p_currency": data.currency,
                "p_transaction_date": data.date.isoformat(),
                "p_description": data.description,
                "p_merchant": data.merchant,
                "p_payment_method": data.payment_method,
            })
            if isinstance(result, list):
                result = result[0] if result else None
            if not isinstance(result, dict) or not result.get("source") or not result.get("destination"):
                raise HTTPException(502, "Atomic transfer operation returned an invalid response")
            return _out(result["source"], result["destination"])

        source_id, dest_id = str(uuid4()), str(uuid4())
        common = {"user_id": user.id, "amount_minor": amount_minor, "currency": data.currency, "type": "transfer", "date": data.date.isoformat(), "category_id": None, "merchant": data.merchant, "payment_method": data.payment_method}
        first = client.insert("transactions", {**common, "id": source_id, "account_id": source["id"], "description": f"Transfer to {dest['name']}" + (f": {data.description}" if data.description else "")})
        if not first: raise HTTPException(502, "Transfer source record could not be created")
        try:
            second = client.insert("transactions", {**common, "id": dest_id, "account_id": dest["id"], "description": f"Transfer from {source['name']}" + (f": {data.description}" if data.description else ""), "transfer_pair_id": source_id})
            if not second: raise HTTPException(502, "Transfer destination record could not be created")
            linked = client.update("transactions", {"id": f"eq.{source_id}", "user_id": f"eq.{user.id}"}, {"transfer_pair_id": dest_id})
            return _out(linked[0] if linked else first[0], second[0])
        except Exception:
            client.delete("transactions", {"id": f"eq.{source_id}", "user_id": f"eq.{user.id}"})
            raise

    account = _account(client, user.id, data.account_id)
    if account["currency"] != data.currency: raise HTTPException(400, "Transaction currency must match the selected account currency")
    if data.category_id:
        cats = client.select("categories", {"select": "id,type", "id": f"eq.{data.category_id}", "or": f"(user_id.eq.{user.id},user_id.is.null)", "limit": "1"})
        if not cats: raise HTTPException(400, "Category is not available to this user")
        expected = "income" if data.transaction_type == "income" else "expense"
        if data.transaction_type in ("income", "expense") and cats[0]["type"] not in (expected, "both"): raise HTTPException(400, "Category type does not match transaction type")
    refund_id = None
    if data.transaction_type == "refund":
        originals = client.select("transactions", {"select": "*", "id": f"eq.{data.original_transaction_id}", "user_id": f"eq.{user.id}", "type": "eq.expense", "limit": "1"})
        if not originals: raise HTTPException(400, "Refund must reference your own expense")
        original = originals[0]
        if original["account_id"] != data.account_id or original["currency"] != data.currency: raise HTTPException(400, "Refund must return to the original expense account and currency")
        refund_id = original["id"]
        if not data.category_id: data.category_id = original.get("category_id")
        # Production Supabase uses a row-locking RPC so concurrent refunds
        # cannot both pass a read-then-insert remaining-balance check.
        if hasattr(client, "rpc"):
            result = client.rpc("create_expense_refund", {
                "p_original_transaction_id": original["id"],
                "p_account_id": account["id"],
                "p_amount_minor": amount_minor,
                "p_currency": data.currency,
                "p_transaction_date": data.date.isoformat(),
                "p_description": data.description,
                "p_merchant": data.merchant,
                "p_payment_method": data.payment_method,
                "p_category_id": data.category_id,
            })
            if isinstance(result, list):
                result = result[0] if result else None
            if not isinstance(result, dict) or not result.get("id"):
                raise HTTPException(502, "Atomic refund operation returned an invalid response")
            return _out(result)
        # Lightweight adapters without RPC retain a compatibility path. This
        # path is not concurrency-safe; production Supabase must use the RPC.
        existing = client.select("transactions", {"select": "amount_minor", "refund_original_id": f"eq.{original['id']}", "user_id": f"eq.{user.id}", "type": "eq.refund"})
        if sum(int(x["amount_minor"]) for x in existing) + amount_minor > int(original["amount_minor"]): raise HTTPException(400, "Refund exceeds remaining refundable amount")
    row = {"user_id": user.id, "account_id": account["id"], "category_id": data.category_id, "amount_minor": amount_minor, "currency": data.currency, "type": data.transaction_type, "date": data.date.isoformat(), "description": data.description, "merchant": data.merchant, "payment_method": data.payment_method, "refund_original_id": refund_id}
    rows = client.insert("transactions", row)
    if not rows: raise HTTPException(502, "Transaction creation returned no record")
    return _out(rows[0])

@router.get("/")
def list_transactions(page: int = Query(1, ge=1), per_page: int = Query(20, ge=1, le=100), transaction_type: str | None = None, account_id: str | None = None, category_id: str | None = None, search: str | None = None, start_date: Date | None = None, end_date: Date | None = None, min_amount: Decimal | None = Query(None, ge=0), max_amount: Decimal | None = Query(None, ge=0), sort_by: str = Query("date", pattern="^(date|amount|created_at|category)$"), sort_direction: str = Query("desc", pattern="^(asc|desc)$"), cursor: str | None = None, ctx=Depends(get_supabase_context)):
    user, client = ctx
    if start_date and end_date and start_date > end_date:
        raise HTTPException(422, "start_date must be on or before end_date")
    params = build_transaction_query_params(
        transaction_type=transaction_type,
        account_id=account_id,
        category_id=category_id,
        search=search,
        start_date=start_date,
        end_date=end_date,
        sort_by=sort_by,
        sort_direction=sort_direction,
    )
    # Category-name ordering needs a category lookup and remains on the legacy
    # shaping path. All other sorts can be filtered, counted and paged in
    # PostgREST before rows cross the network boundary.
    database_page = sort_by != "category" and hasattr(client, "select_page")
    if cursor and sort_by != "date":
        raise HTTPException(422, "Cursor pagination currently requires sort_by=date")
    if database_page:
        params["not.and"] = "(type.eq.transfer,description.like.Transfer from *)"
        if min_amount is not None:
            params["amount_minor"] = f"gte.{money_to_minor(min_amount)}"
        if max_amount is not None:
            params["amount_minor"] = f"lte.{money_to_minor(max_amount)}"
        if min_amount is not None and max_amount is not None:
            existing_and = params.get("and", "")
            combined_filters = [existing_and[1:-1]] if existing_and else []
            combined_filters.extend((
                f"amount_minor.gte.{money_to_minor(min_amount)}",
                f"amount_minor.lte.{money_to_minor(max_amount)}",
            ))
            params["and"] = f"({','.join(combined_filters)})"
            params.pop("amount_minor", None)
        query_params = {"select": "*", "user_id": f"eq.{user.id}", **params}
        if cursor:
            key = _decode_transaction_cursor(cursor)
            op = "lt" if sort_direction == "desc" else "gt"
            cursor_filter = (
                f"(or(date.{op}.{key['date']},"
                f"and(date.eq.{key['date']},created_at.{op}.{key['created_at']}),"
                f"and(date.eq.{key['date']},created_at.eq.{key['created_at']},id.{op}.{key['id']})))"
            )
            existing_and = query_params.get("and")
            query_params["and"] = f"({existing_and[1:-1]},{cursor_filter[1:-1]})" if existing_and else cursor_filter
        rows, database_total = client.select_page(
            "transactions",
            query_params,
            offset=0 if cursor else (page - 1) * per_page,
            limit=per_page + 1 if sort_by == "date" else per_page,
        )
        cat_names = {}
        page_rows, _ = shape_transaction_page(
            rows,
            page=1,
            per_page=per_page,
            sort_by=sort_by,
            sort_direction=sort_direction,
            to_minor=money_to_minor,
        )
        total_count = database_total
        has_more = len(rows) > per_page if sort_by == "date" else False
        if has_more:
            rows = rows[:per_page]
    else:
        rows = _transactions(client, user.id, params)
        cat_names = {}
        if sort_by == "category":
            cat_ids = list({r.get("category_id") for r in rows if r.get("category_id")})
            cat_rows = client.select("categories", {"select": "id,name", "id": f"in.({','.join(cat_ids)})"}) if cat_ids else []
            cat_names = {c["id"]: c["name"].lower() for c in cat_rows}
        # The service exposes a linked debit/credit pair as one logical transfer.
        page_rows, total_count = shape_transaction_page(
            rows,
            page=page,
            per_page=per_page,
            sort_by=sort_by,
            sort_direction=sort_direction,
            category_names=cat_names,
            min_amount=min_amount,
            max_amount=max_amount,
            to_minor=money_to_minor,
        )
    pair_ids = [r.get("transfer_pair_id") for r in page_rows if r["type"] == "transfer" and r.get("transfer_pair_id")]
    pairs = client.select("transactions", {"select": "id,account_id", "id": f"in.({','.join(pair_ids)})", "user_id": f"eq.{user.id}"}) if pair_ids else []
    pair_map = {r["id"]: r for r in pairs}
    next_cursor = _encode_transaction_cursor(page_rows[-1]) if database_page and sort_by == "date" and has_more and page_rows else None
    return {"transactions": [_out(r, pair_map.get(r.get("transfer_pair_id"))) for r in page_rows], "total_count": total_count, "page": page, "per_page": per_page, "next_cursor": next_cursor}

@router.get("/balances")
def balances(ctx=Depends(get_supabase_context)):
    user, client = ctx
    accounts = client.select("accounts", {"select": "id,name,currency,balance_minor", "user_id": f"eq.{user.id}", "is_archived": "eq.false"})
    txs = _transactions(client, user.id)
    balances_by_account = calculate_account_balances(accounts, txs)
    result = [
        {
            "account_id": account["id"],
            "account_name": account["name"],
            "currency": account["currency"],
            "balance": balances_by_account[account["id"]],
        }
        for account in accounts
    ]
    return {"accounts": result}

@router.get("/{transaction_id}")
def get_transaction(transaction_id: str, ctx=Depends(get_supabase_context)):
    user, client = ctx
    rows = client.select("transactions", {"select": "*", "id": f"eq.{transaction_id}", "user_id": f"eq.{user.id}", "limit": "1"})
    if not rows: raise HTTPException(404, "Transaction not found")
    pair = None
    if rows[0].get("transfer_pair_id"):
        matches = client.select("transactions", {"select": "*", "id": f"eq.{rows[0]['transfer_pair_id']}", "user_id": f"eq.{user.id}", "limit": "1"})
        pair = matches[0] if matches else None
    return _out(rows[0], pair)

@router.patch("/{transaction_id}")
def update_transaction(transaction_id: str, data: TransactionPatch, ctx=Depends(get_supabase_context)):
    user, client = ctx
    rows = client.select("transactions", {"select": "*", "id": f"eq.{transaction_id}", "user_id": f"eq.{user.id}", "limit": "1"})
    if not rows: raise HTTPException(404, "Transaction not found")
    row = rows[0]
    if row["type"] == "transfer": raise HTTPException(400, "Edit transfers by deleting and recreating them")
    changes = data.model_dump(exclude_unset=True, exclude_none=True)
    mapped = {("amount_minor" if k == "amount" else k): money_to_minor(v) if k == "amount" else v.isoformat() if k == "date" else v for k, v in changes.items()}
    if not mapped: raise HTTPException(400, "No transaction fields supplied")
    if "date" in changes and changes["date"] > Date.today(): raise HTTPException(400, "Transaction date cannot be in the future")
    if row["type"] == "expense" and "amount" in changes:
        refunds = client.select("transactions", {"select": "amount_minor", "refund_original_id": f"eq.{transaction_id}", "user_id": f"eq.{user.id}"})
        if sum(int(x["amount_minor"]) for x in refunds) > money_to_minor(changes["amount"]): raise HTTPException(400, "Expense amount cannot be lower than refunds already issued")
    if "category_id" in changes and changes["category_id"]:
        cats = client.select("categories", {"select": "id", "id": f"eq.{changes['category_id']}", "or": f"(user_id.eq.{user.id},user_id.is.null)"})
        if not cats: raise HTTPException(400, "Category is not available to this user")
    updated = client.update("transactions", {"id": f"eq.{transaction_id}", "user_id": f"eq.{user.id}"}, mapped)
    if not updated: raise HTTPException(404, "Transaction not found")
    return _out(updated[0])

@router.delete("/{transaction_id}", status_code=204)
def delete_transaction(transaction_id: str, ctx=Depends(get_supabase_context)):
    user, client = ctx
    rows = client.select("transactions", {"select": "*", "id": f"eq.{transaction_id}", "user_id": f"eq.{user.id}", "limit": "1"})
    if not rows: raise HTTPException(404, "Transaction not found")
    row = rows[0]
    if row["type"] == "expense":
        refunds = client.select("transactions", {"select": "id", "refund_original_id": f"eq.{transaction_id}", "user_id": f"eq.{user.id}"})
        if refunds: raise HTTPException(409, "Delete linked refunds before deleting the original expense")
    if row["type"] == "transfer" and row.get("transfer_pair_id"):
        client.delete("transactions", {"id": f"eq.{row['transfer_pair_id']}", "user_id": f"eq.{user.id}"})
    client.delete("transactions", {"id": f"eq.{transaction_id}", "user_id": f"eq.{user.id}"})
