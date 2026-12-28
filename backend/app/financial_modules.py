"""Phase 0-4 financial modules backed by Supabase RLS-scoped Data API calls."""
from datetime import date
from decimal import Decimal
import json
from typing import Literal, Any
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, ConfigDict, model_validator
from app.integrations.supabase import get_supabase_context, money_to_minor, minor_to_money
from app.services.budget_calculations import (
    build_budget_status, calculate_budget_spent_minor, period_end,
)
from app.services.goal_contributions import (
    goal_contribution_filters, next_goal_balance,
)
from app.core.config import settings

router = APIRouter(tags=["financial modules"])

class BudgetIn(BaseModel):
    name: str | None = Field(None, max_length=100)
    category_id: str | None = None
    amount: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    currency: str = Field(default="INR", pattern=r"^[A-Z]{3}$")
    period: Literal["daily", "weekly", "monthly", "quarterly", "yearly", "custom"] = "monthly"
    start_date: date
    end_date: date | None = None
    warning_thresholds: list[int] = Field(default_factory=lambda: [50, 75, 90])

class BudgetPatch(BaseModel):
    name: str | None = Field(None, max_length=100)
    category_id: str | None = None
    amount: Decimal | None = Field(None, gt=0, max_digits=14, decimal_places=2)
    currency: str | None = Field(None, pattern=r"^[A-Z]{3}$")
    period: Literal["daily", "weekly", "monthly", "quarterly", "yearly", "custom"] | None = None
    start_date: date | None = None
    end_date: date | None = None
    warning_thresholds: list[int] | None = None

class GoalIn(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    target_amount: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    current_amount: Decimal = Field(default=Decimal("0"), ge=0, max_digits=14, decimal_places=2)
    currency: str = Field(default="INR", pattern=r"^[A-Z]{3}$")
    target_date: date | None = None
    account_id: str | None = None

    @model_validator(mode="after")
    def validate_goal_amounts(self):
        if self.current_amount > self.target_amount: raise ValueError("current_amount cannot exceed target_amount")
        return self

class GoalPatch(BaseModel):
    title: str | None = Field(None, min_length=1, max_length=100)
    target_amount: Decimal | None = Field(None, gt=0, max_digits=14, decimal_places=2)
    current_amount: Decimal | None = Field(None, ge=0, max_digits=14, decimal_places=2)
    currency: str | None = Field(None, pattern=r"^[A-Z]{3}$")
    target_date: date | None = None
    account_id: str | None = None

class Contribution(BaseModel):
    amount: Decimal = Field(gt=0, max_digits=14, decimal_places=2)

class RecurringIn(BaseModel):
    merchant: str = Field(min_length=1, max_length=200)
    amount: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    currency: str = Field(default="INR", pattern=r"^[A-Z]{3}$")
    category_id: str | None = None
    account_id: str | None = None
    frequency: Literal["daily", "weekly", "monthly", "quarterly", "yearly"]
    day_of_month: int | None = Field(None, ge=1, le=31)
    day_of_week: int | None = Field(None, ge=0, le=6)
    start_date: date
    end_date: date | None = None
    next_expected_date: date
    status: Literal["active", "paused", "cancelled"] = "active"
    confidence: Decimal | None = Field(None, ge=0, le=1)

    @model_validator(mode="after")
    def validate_frequency_fields(self):
        if self.frequency == "monthly" and self.day_of_month is None: raise ValueError("day_of_month is required for monthly payments")
        if self.frequency == "weekly" and self.day_of_week is None: raise ValueError("day_of_week is required for weekly payments")
        if self.end_date and self.end_date < self.start_date: raise ValueError("end_date must not precede start_date")
        return self

class RecurringPatch(BaseModel):
    merchant: str | None = Field(None, min_length=1, max_length=200)
    amount: Decimal | None = Field(None, gt=0, max_digits=14, decimal_places=2)
    currency: str | None = Field(None, pattern=r"^[A-Z]{3}$")
    category_id: str | None = None
    account_id: str | None = None
    frequency: Literal["daily", "weekly", "monthly", "quarterly", "yearly"] | None = None
    day_of_month: int | None = Field(None, ge=1, le=31)
    day_of_week: int | None = Field(None, ge=0, le=6)
    start_date: date | None = None
    end_date: date | None = None
    next_expected_date: date | None = None
    status: Literal["active", "paused", "cancelled"] | None = None
    confidence: Decimal | None = Field(None, ge=0, le=1)

class ReceiptIn(BaseModel):
    file_path: str = Field(min_length=1, max_length=1024)
    file_size: int = Field(gt=0, le=10 * 1024 * 1024)
    mime_type: Literal["image/jpeg", "image/png", "image/webp", "application/pdf"]

class ReceiptPatch(BaseModel):
    extracted_merchant: str | None = Field(None, max_length=200)
    extracted_date: date | None = None
    extracted_total: Decimal | None = Field(None, gt=0, max_digits=14, decimal_places=2)
    extracted_tax: Decimal | None = Field(None, ge=0, max_digits=14, decimal_places=2)
    extracted_items: list[dict[str, Any]] | None = None
    status: Literal["processing", "completed", "failed", "confirmed"] | None = None

class NotificationIn(BaseModel):
    type: Literal["budget_warning", "budget_exceeded", "recurring_due", "recurring_upcoming", "goal_milestone", "goal_completed", "anomaly_detected", "import_complete", "import_failed", "ocr_complete", "ocr_failed"]
    title: str = Field(min_length=1, max_length=100)
    message: str = Field(min_length=1, max_length=500)
    data: dict[str, Any] | None = None


def _owned(client, table, item_id, user_id, select="*"):
    rows = client.select(table, {"select": select, "id": f"eq.{item_id}", "user_id": f"eq.{user_id}", "limit": "1"})
    if not rows: raise HTTPException(404, f"{table.rstrip('s').capitalize()} not found")
    return rows[0]

def _money_out(row, pairs):
    out = dict(row)
    for src, dst in pairs: out[dst] = minor_to_money(out.pop(src)) if out.get(src) is not None else None
    return out

def _budget_spent(client, user_id, budget, start, end):
    params = {"select": "amount_minor,type,date,category_id", "user_id": f"eq.{user_id}", "type": "in.(expense,refund)", "date": f"gte.{start.isoformat()}"}
    txs = client.select("transactions", params)
    # User scoping remains explicit at the persistence boundary; deterministic
    # date/category/refund aggregation is delegated to the domain service.
    return calculate_budget_spent_minor(txs, budget, start, end)


def _period_end(start, period, explicit):
    return period_end(start, period, explicit)

@router.get("/budgets")
def list_budgets(ctx=Depends(get_supabase_context)):
    user, c = ctx; rows = c.select("budgets", {"select":"*", "user_id":f"eq.{user.id}", "order":"start_date.desc"})
    result=[]
    for r in rows:
        start=date.fromisoformat(r["start_date"][:10]); end=_period_end(start,r["period"],date.fromisoformat(r["end_date"][:10]) if r.get("end_date") else None)
        spent = _budget_spent(c, user.id, r, start, end)
        status = build_budget_status(
            spent_minor=spent,
            limit_minor=int(r["amount_minor"]),
            warning_thresholds=r.get("warning_thresholds", []),
        )
        result.append({
            **_money_out(r, [("amount_minor", "amount")]),
            "spent": minor_to_money(status["spent_minor"]),
            "remaining": minor_to_money(status["remaining_minor"]),
            "percentage": status["percentage"],
            "is_over_budget": status["is_over_budget"],
            "triggered_thresholds": status["triggered_thresholds"],
        })
    return {"budgets":result}

@router.post("/budgets",status_code=201)
def create_budget(data:BudgetIn,ctx=Depends(get_supabase_context)):
    user,c=ctx
    if data.end_date and data.end_date<data.start_date: raise HTTPException(422,"end_date must not precede start_date")
    if any(x<1 or x>99 for x in data.warning_thresholds) or len(set(data.warning_thresholds))!=len(data.warning_thresholds): raise HTTPException(422,"warning_thresholds must be unique values from 1 to 99")
    if data.category_id:
        _owned_or_system_category(c,user.id,data.category_id)
    values=data.model_dump(); values["amount_minor"]=money_to_minor(values.pop("amount")); values["start_date"]=data.start_date.isoformat(); values["end_date"]=data.end_date.isoformat() if data.end_date else None; values["user_id"]=user.id
    rows=c.insert("budgets",values)
    return _money_out(rows[0],[("amount_minor","amount")])

def _owned_or_system_category(c,uid,cid):
    rows=c.select("categories",{"select":"id","id":f"eq.{cid}","or":f"(user_id.eq.{uid},user_id.is.null)","limit":"1"})
    if not rows: raise HTTPException(400,"Category is not available to this user")

@router.patch("/budgets/{item_id}")
def update_budget(item_id:str,data:BudgetPatch,ctx=Depends(get_supabase_context)):
    user,c=ctx; _owned(c,"budgets",item_id,user.id); changes=data.model_dump(exclude_unset=True)
    if not changes: raise HTTPException(400,"No budget fields supplied")
    if "amount" in changes and changes["amount"] is not None: changes["amount_minor"]=money_to_minor(changes.pop("amount"))
    for k in ("start_date","end_date"):
        if k in changes and changes[k] is not None: changes[k]=changes[k].isoformat()
    if changes.get("category_id"): _owned_or_system_category(c,user.id,changes["category_id"])
    rows=c.update("budgets",{"id":f"eq.{item_id}","user_id":f"eq.{user.id}"},changes)
    return _money_out(rows[0],[("amount_minor","amount")])

@router.delete("/budgets/{item_id}",status_code=204)
def delete_budget(item_id:str,ctx=Depends(get_supabase_context)):
    user,c=ctx; _owned(c,"budgets",item_id,user.id); c.delete("budgets",{"id":f"eq.{item_id}","user_id":f"eq.{user.id}"})

@router.get("/goals")
def list_goals(ctx=Depends(get_supabase_context)):
    user,c=ctx; rows=c.select("goals",{"select":"*","user_id":f"eq.{user.id}","order":"created_at.desc"}); out=[]
    for r in rows:
        target=int(r["target_amount_minor"]); current=int(r["current_amount_minor"]); remaining=max(0,target-current); days=(date.fromisoformat(r["target_date"][:10])-date.today()).days if r.get("target_date") else None
        out.append({**_money_out(r,[("target_amount_minor","target_amount"),("current_amount_minor","current_amount")]),"remaining":minor_to_money(remaining),"progress_percentage":round(current/target*100,2),"required_monthly_contribution":minor_to_money((remaining*30//days) if days and days>0 else remaining) if days is not None else None,"is_completed":current>=target})
    return {"goals":out}

@router.post("/goals",status_code=201)
def create_goal(data:GoalIn,ctx=Depends(get_supabase_context)):
    user,c=ctx
    if data.current_amount>data.target_amount: raise HTTPException(422,"current_amount cannot exceed target_amount")
    v=data.model_dump(); v.update(user_id=user.id,target_amount_minor=money_to_minor(v.pop("target_amount")),current_amount_minor=money_to_minor(v.pop("current_amount"))); v["target_date"]=data.target_date.isoformat() if data.target_date else None
    if data.account_id: _owned(c,"accounts",data.account_id,user.id)
    rows=c.insert("goals",v); return _money_out(rows[0],[("target_amount_minor","target_amount"),("current_amount_minor","current_amount")])

@router.patch("/goals/{item_id}")
def update_goal(item_id:str,data:GoalPatch,ctx=Depends(get_supabase_context)):
    user,c=ctx; old=_owned(c,"goals",item_id,user.id); v=data.model_dump(exclude_unset=True)
    for src,dst in (("target_amount","target_amount_minor"),("current_amount","current_amount_minor")):
        if src in v and v[src] is not None: v[dst]=money_to_minor(v.pop(src))
    if "target_date" in v and v["target_date"]: v["target_date"]=v["target_date"].isoformat()
    target=int(v.get("target_amount_minor",old["target_amount_minor"])); current=int(v.get("current_amount_minor",old["current_amount_minor"]))
    if current>target: raise HTTPException(422,"Current amount cannot exceed target amount")
    if v.get("account_id"): _owned(c,"accounts",v["account_id"],user.id)
    rows=c.update("goals",{"id":f"eq.{item_id}","user_id":f"eq.{user.id}"},v)
    return _money_out(rows[0],[("target_amount_minor","target_amount"),("current_amount_minor","current_amount")])

@router.post("/goals/{item_id}/contributions")
def contribute_goal(item_id:str,data:Contribution,ctx=Depends(get_supabase_context)):
    user,c=ctx
    row=_owned(c,"goals",item_id,user.id)
    current=int(row["current_amount_minor"])
    target=int(row["target_amount_minor"])
    amount=money_to_minor(data.amount)
    try:
        next_balance = next_goal_balance(
            current_minor=current, target_minor=target, contribution_minor=amount
        )
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    # Compare-and-set: concurrent contributions based on the same old balance
    # cannot both overwrite one another. A loser must reload and retry.
    filters = goal_contribution_filters(
        item_id=item_id, user_id=user.id, expected_current_minor=current
    )
    rows=c.update("goals",filters,{"current_amount_minor":next_balance})
    if not rows:
        raise HTTPException(409,"Goal changed while applying the contribution. Refresh and try again.")
    return _money_out(rows[0],[("target_amount_minor","target_amount"),("current_amount_minor","current_amount")])

@router.delete("/goals/{item_id}",status_code=204)
def delete_goal(item_id:str,ctx=Depends(get_supabase_context)):
    user,c=ctx; _owned(c,"goals",item_id,user.id); c.delete("goals",{"id":f"eq.{item_id}","user_id":f"eq.{user.id}"})

@router.get("/recurring-payments")
def list_recurring(ctx=Depends(get_supabase_context)):
    user,c=ctx; rows=c.select("recurring_payments",{"select":"*","user_id":f"eq.{user.id}","order":"next_expected_date.asc"})
    return {"recurring_payments":[_money_out(r,[("amount_minor","amount")]) for r in rows]}

@router.post("/recurring-payments",status_code=201)
def create_recurring(data:RecurringIn,ctx=Depends(get_supabase_context)):
    user,c=ctx
    if data.end_date and data.end_date<data.start_date: raise HTTPException(422,"end_date must not precede start_date")
    if data.frequency=="monthly" and data.day_of_month is None: raise HTTPException(422,"day_of_month is required for monthly payments")
    if data.frequency=="weekly" and data.day_of_week is None: raise HTTPException(422,"day_of_week is required for weekly payments")
    v=data.model_dump(); v["amount_minor"]=money_to_minor(v.pop("amount")); v["user_id"]=user.id
    for k in ("start_date","end_date","next_expected_date"):
        if v[k] is not None: v[k]=v[k].isoformat()
    if data.account_id: _owned(c,"accounts",data.account_id,user.id)
    if data.category_id: _owned_or_system_category(c,user.id,data.category_id)
    rows=c.insert("recurring_payments",v); return _money_out(rows[0],[("amount_minor","amount")])

@router.patch("/recurring-payments/{item_id}")
def update_recurring(item_id:str,data:RecurringPatch,ctx=Depends(get_supabase_context)):
    user,c=ctx; _owned(c,"recurring_payments",item_id,user.id); v=data.model_dump(exclude_unset=True)
    if "amount" in v and v["amount"] is not None: v["amount_minor"]=money_to_minor(v.pop("amount"))
    for k in ("start_date","end_date","next_expected_date"):
        if k in v and v[k] is not None: v[k]=v[k].isoformat()
    rows=c.update("recurring_payments",{"id":f"eq.{item_id}","user_id":f"eq.{user.id}"},v)
    return _money_out(rows[0],[("amount_minor","amount")])

@router.delete("/recurring-payments/{item_id}",status_code=204)
def delete_recurring(item_id:str,ctx=Depends(get_supabase_context)):
    user,c=ctx; _owned(c,"recurring_payments",item_id,user.id); c.delete("recurring_payments",{"id":f"eq.{item_id}","user_id":f"eq.{user.id}"})

@router.get("/receipts")
def list_receipts(ctx=Depends(get_supabase_context)):
    user,c=ctx; rows=c.select("receipts",{"select":"*","user_id":f"eq.{user.id}","order":"created_at.desc"})
    return {"receipts":[_money_out(r,[("extracted_total_minor","extracted_total"),("extracted_tax_minor","extracted_tax")]) for r in rows]}

@router.post("/receipts",status_code=201)
def create_receipt(data:ReceiptIn,ctx=Depends(get_supabase_context)):
    user,c=ctx
    if not data.file_path.startswith(f"{user.id}/"): raise HTTPException(422,"Receipt file_path must be scoped to the authenticated user")
    rows=c.insert("receipts",{"user_id":user.id,**data.model_dump(),"status":"processing"})
    return rows[0]

@router.patch("/receipts/{item_id}")
def update_receipt(item_id:str,data:ReceiptPatch,ctx=Depends(get_supabase_context)):
    user,c=ctx; _owned(c,"receipts",item_id,user.id); v=data.model_dump(exclude_unset=True)
    for src,dst in (("extracted_total","extracted_total_minor"),("extracted_tax","extracted_tax_minor")):
        if src in v and v[src] is not None: v[dst]=money_to_minor(v.pop(src))
    rows=c.update("receipts",{"id":f"eq.{item_id}","user_id":f"eq.{user.id}"},v)
    return _money_out(rows[0],[("extracted_total_minor","extracted_total"),("extracted_tax_minor","extracted_tax")])

@router.delete("/receipts/{item_id}",status_code=204)
def delete_receipt(item_id:str,ctx=Depends(get_supabase_context)):
    user,c=ctx; _owned(c,"receipts",item_id,user.id); c.delete("receipts",{"id":f"eq.{item_id}","user_id":f"eq.{user.id}"})

def _deliver_browser_push(client, user_id, notifications):
    """Deliver eligible financial alerts to this user's registered browsers."""
    if not notifications or not settings.VAPID_PUBLIC_KEY or not settings.VAPID_PRIVATE_KEY:
        return
    try:
        from pywebpush import webpush, WebPushException
        profile = client.select(
            "profiles",
            {"select": "notification_settings", "id": f"eq.{user_id}", "limit": "1"},
        )
        preferences = (profile[0].get("notification_settings") or {}) if profile else {}
        if not preferences.get("push_enabled", False):
            return

        subscriptions = client.select(
            "web_push_subscriptions",
            {"select": "id,subscription", "user_id": f"eq.{user_id}", "limit": "20"},
        )
        if not subscriptions:
            return

        delivered_types = {
            "budget_warning": "budget_warnings",
            "budget_exceeded": "budget_warnings",
            "recurring_due": "recurring_reminders",
            "recurring_upcoming": "recurring_reminders",
            "goal_completed": "goal_milestones",
            "goal_milestone": "goal_milestones",
            "anomaly_detected": "anomaly_alerts",
        }
        for notification in notifications:
            preference_key = delivered_types.get(notification.get("type"))
            if preference_key and not preferences.get(preference_key, True):
                continue
            payload = json.dumps({
                "title": notification.get("title") or "SmartSpend AI",
                "body": notification.get("message") or "You have a new financial alert.",
                "url": "/",
                "tag": str(
                    (notification.get("data") or {}).get("event_key")
                    or notification.get("type")
                    or "smartspend-alert"
                ),
            })
            for subscription in subscriptions:
                try:
                    webpush(
                        subscription_info=subscription["subscription"],
                        data=payload,
                        vapid_private_key=settings.VAPID_PRIVATE_KEY,
                        vapid_claims={"sub": settings.VAPID_SUBJECT},
                    )
                except WebPushException as exc:
                    status = getattr(getattr(exc, "response", None), "status_code", None)
                    if status in (404, 410):
                        client.delete(
                            "web_push_subscriptions",
                            {"id": f"eq.{subscription['id']}", "user_id": f"eq.{user_id}"},
                        )
                    # Provider outages must never break in-app notification creation.
    except Exception:
        # Push is optional; the in-app notification remains authoritative.
        return

def _generate_financial_notifications(client, user_id):
    """Create idempotent in-app alerts and push newly-created alerts to subscribed browsers."""
    today = date.today()
    existing = client.select("notifications", {"select":"data", "user_id":f"eq.{user_id}", "order":"created_at.desc", "limit":"500"})
    seen = {str((row.get("data") or {}).get("event_key")) for row in existing}
    pending = []
    budgets = client.select("budgets", {"select":"*", "user_id":f"eq.{user_id}"})
    for budget in budgets:
        start = date.fromisoformat(budget["start_date"][:10])
        end = _period_end(start, budget["period"], date.fromisoformat(budget["end_date"][:10]) if budget.get("end_date") else None)
        if not start <= today <= end: continue
        limit = int(budget["amount_minor"])
        if limit <= 0: continue
        spent = _budget_spent(client, user_id, budget, start, end)
        percent = spent / limit * 100
        for threshold in budget.get("warning_thresholds") or []:
            key = f"budget:{budget['id']}:{threshold}:{today.isoformat()}"
            if percent >= int(threshold) and key not in seen:
                pending.append({"user_id":user_id,"type":"budget_exceeded" if percent >= 100 else "budget_warning","title":"Budget limit reached" if percent >= 100 else "Budget getting close","message":f"{budget.get('name') or 'Your budget'} has used {percent:.0f}% of its limit.","data":{"event_key":key,"budget_id":budget["id"],"threshold":threshold}})
    recurring = client.select("recurring_payments", {"select":"*", "user_id":f"eq.{user_id}", "status":"eq.active"})
    for payment in recurring:
        due = date.fromisoformat(payment["next_expected_date"][:10])
        days = (due - today).days
        if 0 <= days <= 3:
            key = f"recurring:{payment['id']}:{due.isoformat()}"
            if key not in seen:
                pending.append({"user_id":user_id,"type":"recurring_due" if days == 0 else "recurring_upcoming","title":"Payment due today" if days == 0 else "Upcoming recurring payment","message":f"{payment['merchant']} · {minor_to_money(int(payment['amount_minor']))} is due { 'today' if days == 0 else f'in {days} day(s)' }.","data":{"event_key":key,"recurring_payment_id":payment["id"]}})
    goals = client.select("goals", {"select":"*", "user_id":f"eq.{user_id}"})
    for goal in goals:
        if int(goal["current_amount_minor"]) >= int(goal["target_amount_minor"]):
            key = f"goal-completed:{goal['id']}"
            if key not in seen:
                pending.append({"user_id":user_id,"type":"goal_completed","title":"Savings goal completed!","message":f"You reached your {goal['title']} savings goal.","data":{"event_key":key,"goal_id":goal["id"]}})
    if pending:
        client.insert("notifications", pending)
        _deliver_browser_push(client, user_id, pending)


@router.get("/notifications")
def list_notifications(unread_only:bool=False,page:int=Query(1,ge=1),per_page:int=Query(50,ge=1,le=100),ctx=Depends(get_supabase_context)):
    user,c=ctx; _generate_financial_notifications(c,user.id); p={"select":"*","user_id":f"eq.{user.id}","order":"created_at.desc"}
    if unread_only: p["read_at"]="is.null"
    rows=c.select("notifications",p); start=(page-1)*per_page
    return {"notifications":rows[start:start+per_page],"total_count":len(rows),"unread_count":sum(1 for x in rows if x.get("read_at") is None),"page":page,"per_page":per_page}

@router.post("/notifications",status_code=201)
def create_notification(data:NotificationIn,ctx=Depends(get_supabase_context)):
    user,c=ctx
    notification={"user_id":user.id,**data.model_dump()}
    rows=c.insert("notifications",notification)
    _deliver_browser_push(c,user.id,[notification])
    return rows[0]

@router.patch("/notifications/{item_id}/read")
def mark_notification_read(item_id:str,ctx=Depends(get_supabase_context)):
    user,c=ctx; _owned(c,"notifications",item_id,user.id); rows=c.update("notifications",{"id":f"eq.{item_id}","user_id":f"eq.{user.id}"},{"read_at":date.today().isoformat()}); return rows[0]

@router.post("/notifications/read-all")
def mark_all_notifications_read(ctx=Depends(get_supabase_context)):
    user,c=ctx; rows=c.update("notifications",{"user_id":f"eq.{user.id}","read_at":"is.null"},{"read_at":date.today().isoformat()}); return {"updated_count":len(rows)}

@router.delete("/notifications/{item_id}",status_code=204)
def delete_notification(item_id:str,ctx=Depends(get_supabase_context)):
    user,c=ctx; _owned(c,"notifications",item_id,user.id); c.delete("notifications",{"id":f"eq.{item_id}","user_id":f"eq.{user.id}"})
