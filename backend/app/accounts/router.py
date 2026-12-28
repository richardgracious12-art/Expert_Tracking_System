from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from app.integrations.supabase import get_supabase_context, money_to_minor, minor_to_money
from app.services.account_balances import serialize_account

router = APIRouter(prefix="/accounts", tags=["accounts"])

class AccountIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    account_type: str = Field(default="cash", pattern="^(cash|bank|credit_card|wallet|investment|other)$")
    currency: str = Field(default="INR", pattern="^[A-Z]{3}$")
    opening_balance: Decimal = Field(default=Decimal("0.00"), max_digits=14, decimal_places=2)

class AccountPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    account_type: str | None = Field(default=None, pattern="^(cash|bank|credit_card|wallet|investment|other)$")
    currency: str | None = Field(default=None, pattern="^[A-Z]{3}$")
    opening_balance: Decimal | None = Field(default=None, max_digits=14, decimal_places=2)


def _out(row, transactions):
    return serialize_account(row, transactions)


def _accounts(client, user_id, include_archived=False):
    params = {"select": "*", "user_id": f"eq.{user_id}", "order": "created_at.asc"}
    if not include_archived: params["is_archived"] = "eq.false"
    rows = client.select("accounts", params)
    txs = client.select("transactions", {"select": "id,account_id,amount_minor,type,transfer_pair_id,description", "user_id": f"eq.{user_id}"})
    return [_out(row, txs) for row in rows]

@router.get("/")
def list_accounts(include_archived: bool = False, page: int = Query(1, ge=1), per_page: int = Query(50, ge=1, le=100), ctx=Depends(get_supabase_context)):
    user, client = ctx
    rows = _accounts(client, user.id, include_archived)
    start = (page - 1) * per_page
    return {"accounts": rows[start:start + per_page], "total_count": len(rows), "page": page, "per_page": per_page}

@router.post("/", status_code=201)
def create_account(data: AccountIn, ctx=Depends(get_supabase_context)):
    user, client = ctx
    row = client.insert("accounts", {"user_id": user.id, "name": data.name.strip(), "type": "card" if data.account_type == "credit_card" else data.account_type, "currency": data.currency, "balance_minor": money_to_minor(data.opening_balance)})
    if not row: raise HTTPException(502, "Account creation returned no record")
    return _out(row[0], [])

@router.get("/{account_id}")
def get_account(account_id: str, ctx=Depends(get_supabase_context)):
    user, client = ctx
    rows = client.select("accounts", {"select": "*", "id": f"eq.{account_id}", "user_id": f"eq.{user.id}", "limit": "1"})
    if not rows: raise HTTPException(404, "Account not found")
    txs = client.select("transactions", {"select": "id,account_id,amount_minor,type,transfer_pair_id,description", "user_id": f"eq.{user.id}"})
    return _out(rows[0], txs)

@router.patch("/{account_id}")
def update_account(account_id: str, data: AccountPatch, ctx=Depends(get_supabase_context)):
    user, client = ctx
    changes = data.model_dump(exclude_unset=True, exclude_none=True)
    if not changes: raise HTTPException(400, "No account fields supplied")
    mapped = {}
    for key, value in changes.items():
        if key == "account_type": mapped["type"] = "card" if value == "credit_card" else value
        elif key == "opening_balance": mapped["balance_minor"] = money_to_minor(value)
        else: mapped[key] = value.strip() if key == "name" else value
    rows = client.update("accounts", {"id": f"eq.{account_id}", "user_id": f"eq.{user.id}"}, mapped)
    if not rows: raise HTTPException(404, "Account not found")
    txs = client.select("transactions", {"select": "id,account_id,amount_minor,type,transfer_pair_id,description", "user_id": f"eq.{user.id}"})
    return _out(rows[0], txs)

@router.delete("/{account_id}", status_code=204)
def archive_account(account_id: str, ctx=Depends(get_supabase_context)):
    user, client = ctx
    rows = client.update("accounts", {"id": f"eq.{account_id}", "user_id": f"eq.{user.id}"}, {"is_archived": True})
    if not rows: raise HTTPException(404, "Account not found")
