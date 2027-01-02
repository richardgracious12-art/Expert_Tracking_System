from datetime import date as Date
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from app.integrations.supabase import get_supabase_context, money_to_minor, minor_to_money

router = APIRouter(prefix="/people-settlements", tags=["people & settlements"])

class ItemIn(BaseModel):
    person_name: str = Field(min_length=1, max_length=120)
    person_contact: str | None = Field(default=None, max_length=160)
    kind: str = Field(pattern="^(lent|borrowed|entrusted|transfer)$")
    amount: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    currency: str = Field(default="INR", pattern="^INR$")
    transaction_date: Date
    due_date: Date | None = None
    purpose: str = Field(default="", max_length=500)

class PaymentIn(BaseModel):
    amount: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    payment_date: Date
    note: str = Field(default="", max_length=300)

def _out(row, payments):
    total = int(row["amount_minor"])
    is_transfer = row["kind"] == "transfer"
    paid = total if is_transfer else sum(int(p["amount_minor"]) for p in payments)
    due = row.get("due_date")
    status = "settled" if is_transfer or paid >= total else ("overdue" if due and due < Date.today().isoformat() else ("partially_paid" if paid else "open"))
    return {
        "id": row["id"], "person_name": row["person_name"], "person_contact": row.get("person_contact"),
        "kind": row["kind"], "amount": float(minor_to_money(total)), "paid": float(minor_to_money(paid)),
        "remaining": 0.0 if is_transfer else float(minor_to_money(max(0, total - paid))),
        "currency": row["currency"], "transaction_date": row["transaction_date"],
        "due_date": None if is_transfer else due, "purpose": row.get("purpose") or "", "status": status,
        "payments": [{"id": p["id"], "amount": float(minor_to_money(int(p["amount_minor"]))), "payment_date": p["payment_date"], "note": p.get("note") or ""} for p in payments],
    }

@router.get("/")
def list_items(ctx=Depends(get_supabase_context)):
    user, client = ctx
    rows = client.select("people_money_items", {"select": "*", "user_id": f"eq.{user.id}", "order": "transaction_date.desc,created_at.desc"})
    ids = [r["id"] for r in rows]
    payments = client.select("people_money_payments", {"select": "*", "user_id": f"eq.{user.id}", "item_id": f"in.({','.join(ids)})", "order": "payment_date.desc,created_at.desc"}) if ids else []
    grouped = {}
    for p in payments:
        grouped.setdefault(p["item_id"], []).append(p)
    return {"items": [_out(row, grouped.get(row["id"], [])) for row in rows]}

@router.post("/", status_code=201)
def create_item(data: ItemIn, ctx=Depends(get_supabase_context)):
    user, client = ctx
    if data.transaction_date > Date.today():
        raise HTTPException(400, "Date cannot be in the future")
    if data.kind != "transfer" and data.due_date and data.due_date < data.transaction_date:
        raise HTTPException(400, "Due date cannot be before the transaction date")
    rows = client.insert("people_money_items", {
        "user_id": user.id, "person_name": data.person_name.strip(), "person_contact": data.person_contact,
        "kind": data.kind, "amount_minor": money_to_minor(data.amount), "currency": data.currency,
        "transaction_date": data.transaction_date.isoformat(),
        "due_date": data.due_date.isoformat() if data.kind != "transfer" and data.due_date else None,
        "purpose": data.purpose.strip(),
    })
    if not rows:
        raise HTTPException(502, "Could not create the settlement record")
    return _out(rows[0], [])

@router.post("/{item_id}/payments", status_code=201)
def record_payment(item_id: str, data: PaymentIn, ctx=Depends(get_supabase_context)):
    user, client = ctx
    if data.payment_date > Date.today():
        raise HTTPException(400, "Payment date cannot be in the future")
    result = client.rpc("record_people_money_payment", {"p_item_id": item_id, "p_amount_minor": money_to_minor(data.amount), "p_payment_date": data.payment_date.isoformat(), "p_note": data.note})
    if isinstance(result, list):
        result = result[0] if result else None
    if not isinstance(result, dict):
        raise HTTPException(502, "Payment could not be recorded")
    return result
