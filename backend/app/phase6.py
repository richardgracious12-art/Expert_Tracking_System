"""Phase 6 reporting, CSV import/export and financial insights."""
import csv
import io
from collections import defaultdict
from datetime import date
from decimal import Decimal, InvalidOperation
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from app.integrations.supabase import get_supabase_context, money_to_minor, minor_to_money

router = APIRouter(prefix="/phase6", tags=["Phase 6 - reports and data"])

@router.get("/reports/summary")
def report_summary(start_date: date, end_date: date, ctx=Depends(get_supabase_context)):
    if end_date < start_date: raise HTTPException(422, "end_date must not precede start_date")
    user, client = ctx
    rows = client.select("transactions", {"select":"id,date,type,amount_minor,currency,category_id,account_id,description", "user_id":f"eq.{user.id}", "date":f"gte.{start_date.isoformat()}", "order":"date.asc"})
    rows = [r for r in rows if date.fromisoformat(r["date"][:10]) <= end_date]
    totals = defaultdict(int); categories = defaultdict(int); months = defaultdict(lambda: defaultdict(int)); accounts = defaultdict(int)
    for r in rows:
        kind = r.get("type")
        amt = int(r.get("amount_minor") or 0)
        if kind not in ("income", "expense", "refund"): continue
        if kind == "refund":
            # Refunds offset expense reporting, not income.
            totals["expense"] -= amt
            categories[r.get("category_id") or "uncategorized"] -= amt
            months[r["date"][:7]]["expense"] -= amt
            accounts[r.get("account_id") or "unknown"] -= amt
        else:
            totals[kind] += amt
            if kind == "expense": categories[r.get("category_id") or "uncategorized"] += amt
            months[r["date"][:7]][kind] += amt
            accounts[r.get("account_id") or "unknown"] += amt
    return {
      "period":{"start_date":start_date.isoformat(),"end_date":end_date.isoformat()},
      "income":minor_to_money(totals["income"]), "expenses":minor_to_money(max(0,totals["expense"])),
      "net_cash_flow":minor_to_money(totals["income"]-totals["expense"]),
      "transaction_count":len(rows),
      "category_spending":[{"category_id":k,"amount":minor_to_money(max(0,v))} for k,v in sorted(categories.items(),key=lambda x:x[1],reverse=True)],
      "monthly_trend":[{"month":k,"income":minor_to_money(v["income"]),"expenses":minor_to_money(max(0,v["expense"]))} for k,v in sorted(months.items())],
      "account_activity":[{"account_id":k,"net_activity":minor_to_money(v)} for k,v in accounts.items()]
    }

@router.get("/transactions/export.csv")
def export_transactions(ctx=Depends(get_supabase_context)):
    user, client = ctx
    rows = client.select("transactions", {"select":"id,date,type,amount_minor,currency,account_id,category_id,description,merchant,payment_method", "user_id":f"eq.{user.id}", "order":"date.asc"})
    stream = io.StringIO()
    writer = csv.writer(stream)
    writer.writerow(["id","date","type","amount","currency","account_id","category_id","description","merchant","payment_method"])
    for r in rows:
        writer.writerow([r.get("id"),r.get("date"),r.get("type"),minor_to_money(int(r.get("amount_minor") or 0)),r.get("currency"),r.get("account_id"),r.get("category_id"),r.get("description"),r.get("merchant"),r.get("payment_method")])
    stream.seek(0)
    return StreamingResponse(iter([stream.getvalue()]), media_type="text/csv", headers={"Content-Disposition":'attachment; filename="smartspend-transactions.csv"'})

@router.post("/transactions/import")
async def import_transactions(file: UploadFile = File(...), ctx=Depends(get_supabase_context)):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(415, "Upload a CSV file.")
    raw = await file.read()
    if len(raw) > 5 * 1024 * 1024: raise HTTPException(413, "CSV must be 5 MB or smaller.")
    try:
        text = raw.decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(text))
    except UnicodeDecodeError: raise HTTPException(422, "CSV must use UTF-8 encoding.")
    required = {"date","type","amount","account_id","description"}
    if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
        raise HTTPException(422, "CSV needs columns: date,type,amount,account_id,description (currency and category_id are optional).")
    user, client = ctx
    accounts = {r["id"] for r in client.select("accounts", {"select":"id","user_id":f"eq.{user.id}"})}
    categories = {r["id"] for r in client.select("categories", {"select":"id","or":f"(user_id.eq.{user.id},user_id.is.null)"})}
    existing = client.select("transactions", {"select":"date,type,amount_minor,account_id,description","user_id":f"eq.{user.id}"})
    seen = {(r.get("date","")[:10],r.get("type"),int(r.get("amount_minor") or 0),r.get("account_id"),(r.get("description") or "").strip().lower()) for r in existing}
    imported=0; duplicates=0; errors=[]
    for line,row in enumerate(reader,start=2):
        try:
            d=date.fromisoformat((row.get("date") or "").strip())
            kind=(row.get("type") or "").strip().lower()
            if kind not in ("income","expense"): raise ValueError("type must be income or expense")
            amount=Decimal((row.get("amount") or "").strip())
            if not amount.is_finite() or amount <= 0 or amount.as_tuple().exponent < -2: raise ValueError("amount must be positive with at most 2 decimal places")
            account=(row.get("account_id") or "").strip()
            if account not in accounts: raise ValueError("account_id does not belong to the signed-in user")
            category=(row.get("category_id") or "").strip() or None
            if category and category not in categories: raise ValueError("category_id is not available to this user")
            currency=(row.get("currency") or "INR").strip().upper()
            if len(currency)!=3: raise ValueError("currency must be a 3-letter code")
            description=(row.get("description") or "").strip()
            if not description: raise ValueError("description is required")
            minor=money_to_minor(amount)
            fingerprint=(d.isoformat(),kind,minor,account,description.lower())
            if fingerprint in seen:
                duplicates+=1; continue
            payload={"user_id":user.id,"account_id":account,"category_id":category,"date":d.isoformat(),"type":kind,"amount_minor":minor,"currency":currency,"description":description,"merchant":(row.get("merchant") or "").strip() or None,"payment_method":(row.get("payment_method") or "").strip() or None}
            client.insert("transactions",payload); seen.add(fingerprint); imported+=1
        except (ValueError, InvalidOperation, KeyError) as exc:
            errors.append({"row":line,"error":str(exc)})
        except Exception as exc:
            errors.append({"row":line,"error":"Could not save row: "+str(exc)[:180]})
    return {"imported":imported,"duplicates_skipped":duplicates,"errors":errors,"total_rows":imported+duplicates+len(errors)}
