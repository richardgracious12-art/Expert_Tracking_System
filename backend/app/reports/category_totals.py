from datetime import date
from fastapi import APIRouter, Depends
from app.integrations.supabase import get_supabase_context, minor_to_money
router = APIRouter(prefix="/reports", tags=["reports"])
@router.get("/category-totals")
def category_totals(start_date: date | None = None, end_date: date | None = None, ctx=Depends(get_supabase_context)):
    user, client = ctx
    params = {"select": "category_id,type,amount_minor,refund_original_id", "user_id": f"eq.{user.id}", "type": "in.(expense,refund)"}
    if start_date: params["date"] = f"gte.{start_date.isoformat()}"
    if end_date: params["date"] = f"lte.{end_date.isoformat()}"
    rows = client.select("transactions", params)
    originals = {r["id"]: r for r in client.select("transactions", {"select": "id,category_id", "user_id": f"eq.{user.id}"})}
    totals = {}
    for row in rows:
        category_id = row.get("category_id")
        if row["type"] == "refund" and row.get("refund_original_id") in originals:
            category_id = originals[row["refund_original_id"]].get("category_id")
        key = category_id or "uncategorized"
        bucket = totals.setdefault(key, {"category_id": category_id, "expense": 0, "refund": 0, "net_expense": 0})
        amount = minor_to_money(row["amount_minor"])
        if row["type"] == "expense": bucket["expense"] += amount; bucket["net_expense"] += amount
        else: bucket["refund"] += amount; bucket["net_expense"] -= amount
    ids = [v["category_id"] for v in totals.values() if v["category_id"]]
    categories = client.select("categories", {"select": "id,name", "id": f"in.({','.join(ids)})"}) if ids else []
    names = {c["id"]: c["name"] for c in categories}
    return {"categories": [{**v, "category_name": names.get(v["category_id"], "Uncategorized")} for v in totals.values()]}
