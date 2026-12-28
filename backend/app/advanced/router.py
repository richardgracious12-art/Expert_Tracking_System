"""Phase 12 advanced finance endpoints. All data access is scoped to the authenticated user's JWT/RLS."""
from __future__ import annotations
from datetime import date, timedelta
from decimal import Decimal
from typing import Literal
from uuid import uuid4
import httpx
import json
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from app.integrations.supabase import get_supabase_context
from app.core.config import settings

router = APIRouter(prefix="/advanced", tags=["phase-12-advanced"])

def _minor(row, key="amount_minor"):
    return Decimal(int(row.get(key) or 0)) / Decimal(100)

@router.get("/financial-health")
def financial_health(ctx=Depends(get_supabase_context)):
    user, db = ctx
    today = date.today()
    start = today.replace(day=1) - timedelta(days=365)
    tx = db.select("transactions", {"select":"amount_minor,type,date,currency","user_id":f"eq.{user.id}","date":f"gte.{start.isoformat()}","order":"date.asc","limit":"5000"})
    budgets = db.select("budgets", {"select":"amount_minor,start_date,end_date,currency","user_id":f"eq.{user.id}","limit":"500"})
    goals = db.select("goals", {"select":"target_amount_minor,current_amount_minor,currency","user_id":f"eq.{user.id}","limit":"500"})
    accounts = db.select("accounts", {"select":"balance_minor,currency,is_archived","user_id":f"eq.{user.id}","is_archived":"eq.false","limit":"500"})
    # Scores only combine records in the profile's default currency; never silently mix currencies.
    currencies = {r.get("currency","INR") for r in tx}
    currencies |= {r.get("currency","INR") for r in accounts}
    currency = next(iter(currencies)) if len(currencies)==1 else None
    if currency is None:
        return {"score":None,"label":"Insufficient comparable data","currency":None,"components":{},"assumptions":["Multiple currencies are present; convert or filter to one currency before scoring.","This is an awareness indicator, not a credit score."],"months_observed":0}
    months = {(date.fromisoformat(r["date"][:10]).year,date.fromisoformat(r["date"][:10]).month) for r in tx if r.get("currency",currency)==currency}
    month_count=max(1,len(months))
    monthly={}
    for r in tx:
        if r.get("currency",currency)!=currency: continue
        key=r["date"][:7]; monthly.setdefault(key,{"income":0,"expense":0})
        if r["type"]=="income": monthly[key]["income"]+=int(r["amount_minor"])
        elif r["type"] in ("expense","refund"): monthly[key]["expense"] += int(r["amount_minor"])*(1 if r["type"]=="expense" else -1)
    budget_months=sum(1 for m in monthly.values() if m["expense"] <= sum(int(b["amount_minor"]) for b in budgets if b.get("currency",currency)==currency))
    budget_consistency=budget_months/month_count if monthly else 0
    incomes=[m["income"] for m in monthly.values()]
    expenses=[m["expense"] for m in monthly.values()]
    total_income=sum(incomes); total_expense=sum(expenses)
    savings_rate=max(0,min(1,(total_income-total_expense)/total_income)) if total_income else 0
    mean=sum(expenses)/len(expenses) if expenses else 0
    if len(expenses)>1 and mean>0:
        variance=sum((x-mean)**2 for x in expenses)/len(expenses)
        cv=(variance**0.5)/mean
        variability=1/(1+cv)
    else: variability=0.5 if expenses else 0
    goal_progress=sum(min(1,int(g["current_amount_minor"])/max(1,int(g["target_amount_minor"]))) for g in goals if g.get("currency",currency)==currency)/max(1,len([g for g in goals if g.get("currency",currency)==currency]))
    balances=sum(int(a["balance_minor"]) for a in accounts if a.get("currency",currency)==currency)
    avg_monthly_expense=(total_expense/max(1,len(monthly))) if monthly else 0
    emergency=min(1,balances/max(1,avg_monthly_expense*6))
    parts={"budget_consistency":budget_consistency,"savings_rate":savings_rate,"spending_stability":variability,"goal_progress":goal_progress,"emergency_fund_coverage":emergency}
    score=round(100*(.30*budget_consistency+.25*savings_rate+.20*variability+.15*goal_progress+.10*emergency))
    return {"score":score,"label":"For awareness only — not a credit score","currency":currency,"components":{k:round(v*100,1) for k,v in parts.items()},"weights":{"budget_consistency":.30,"savings_rate":.25,"spending_stability":.20,"goal_progress":.15,"emergency_fund_coverage":.10},"assumptions":["Only the most recent 12 months of available transactions are considered.","Records in mixed currencies are not combined.","Budget consistency is estimated from months with observed transactions against active budget totals.","Emergency coverage uses current non-archived account balances divided by six months of observed average expenses.","Missing history, goals or budgets contribute zero; this is not financial advice."],"months_observed":len(months)}

class ScenarioIn(BaseModel):
    monthly_income: Decimal = Field(ge=0, max_digits=14, decimal_places=2)
    monthly_expenses: Decimal = Field(ge=0, max_digits=14, decimal_places=2)
    income_change_pct: Decimal = Field(default=0, ge=-100, le=500)
    expense_change_pct: Decimal = Field(default=0, ge=-100, le=500)
    months: int = Field(default=12, ge=1, le=120)
    one_time_savings: Decimal = Field(default=0, ge=0, max_digits=14, decimal_places=2)

@router.post("/scenario")
def scenario(data: ScenarioIn, ctx=Depends(get_supabase_context)):
    income=data.monthly_income*(Decimal("1")+data.income_change_pct/Decimal("100"))
    expense=data.monthly_expenses*(Decimal("1")+data.expense_change_pct/Decimal("100"))
    monthly=income-expense
    return {"monthly_income":str(income.quantize(Decimal(".01"))),"monthly_expenses":str(expense.quantize(Decimal(".01"))),"monthly_surplus":str(monthly.quantize(Decimal(".01"))),"projected_savings":str((monthly*data.months+data.one_time_savings).quantize(Decimal(".01"))),"months":data.months,"assumptions":["Amounts are nominal and held constant for the selected period.","No interest, inflation, taxes or investment returns are included.","This is a hypothetical scenario, not a forecast or financial advice."]}

@router.get("/spending-clusters")
def spending_clusters(ctx=Depends(get_supabase_context)):
    user,db=ctx
    rows=db.select("transactions",{"select":"amount_minor,type,date,category_id,description,currency","user_id":f"eq.{user.id}","type":"eq.expense","order":"date.desc","limit":"2000"})
    if len(rows)<30:
        return {"status":"insufficient_data","minimum_transactions":30,"available_transactions":len(rows),"clusters":[],"message":"Add at least 30 expense transactions before clustering is attempted."}
    # Deterministic, interpretable clustering on amount and calendar month; avoid dependency on labels.
    import numpy as np
    from sklearn.cluster import KMeans
    X=np.array([[float(r["amount_minor"]),int(r["date"][5:7])] for r in rows],dtype=float)
    X[:,0]=np.log1p(X[:,0])
    k=min(4,max(2,len(rows)//15))
    model=KMeans(n_clusters=k,random_state=42,n_init=10).fit(X)
    clusters=[]
    for i in range(k):
        group=[r for r,label in zip(rows,model.labels_) if int(label)==i]
        if not group: continue
        clusters.append({"cluster":i,"transaction_count":len(group),"average_amount":round(sum(int(r["amount_minor"]) for r in group)/len(group)/100,2),"common_categories":list(dict.fromkeys(r.get("category_id") for r in group if r.get("category_id")))[:5],"interpretation":"Group of expenses with similar amount and calendar-month patterns; clusters are descriptive, not behavioral diagnoses."})
    return {"status":"ok","algorithm":"KMeans(log(amount_minor), calendar_month), k-means++ initialization, random_state=42","clusters":clusters,"limitations":["Clustering is exploratory and does not infer intent or necessity.","Only expense transactions in this user's account are included."]}

class CurrencyIn(BaseModel):
    amount: Decimal = Field(gt=0, max_digits=14, decimal_places=4)
    source: str = Field(pattern="^[A-Z]{3}$")
    target: str = Field(pattern="^[A-Z]{3}$")
    on_date: date | None = None

@router.post("/currency/convert")
def currency_convert(data: CurrencyIn, ctx=Depends(get_supabase_context)):
    if data.source==data.target:
        return {"amount":str(data.amount),"source":data.source,"target":data.target,"rate":"1","rate_date":(data.on_date or date.today()).isoformat(),"provider":"identity","converted_amount":str(data.amount)}
    endpoint=f"https://api.frankfurter.app/{(data.on_date or date.today()).isoformat()}"
    try:
        resp=httpx.get(endpoint,params={"from":data.source,"to":data.target},timeout=8)
        resp.raise_for_status(); payload=resp.json()
        rate=Decimal(str(payload["rates"][data.target]))
    except Exception as exc:
        raise HTTPException(502,"Exchange-rate provider unavailable for this currency/date; no conversion was performed.") from exc
    return {"amount":str(data.amount),"source":data.source,"target":data.target,"rate":str(rate),"rate_date":payload.get("date"),"provider":"Frankfurter API (ECB reference rates)","converted_amount":str((data.amount*rate).quantize(Decimal(".01"))),"disclaimer":"Indicative reference conversion; not a transaction settlement rate."}

class NotificationPrefs(BaseModel):
    budget_warnings: bool=True
    recurring_reminders: bool=True
    goal_milestones: bool=True
    anomaly_alerts: bool=True
    email_enabled: bool=False
    push_enabled: bool=False

@router.get("/notification-preferences")
def get_notification_preferences(ctx=Depends(get_supabase_context)):
    user,db=ctx
    rows=db.select("profiles",{"select":"notification_settings","id":f"eq.{user.id}","limit":"1"})
    return rows[0].get("notification_settings",{}) if rows else {}
@router.put("/notification-preferences")
def set_notification_preferences(data: NotificationPrefs,ctx=Depends(get_supabase_context)):
    user,db=ctx
    rows=db.update("profiles",{"id":f"eq.{user.id}"},{"notification_settings":data.model_dump()})
    if not rows: raise HTTPException(404,"Profile not found")
    return {"notification_settings":data.model_dump(),"delivery_note":"Preferences saved. Push delivery requires a registered device token; email delivery requires SMTP configuration."}

class GroupIn(BaseModel):
    name: str=Field(min_length=1,max_length=100)
    currency: str=Field(default="INR",pattern="^[A-Z]{3}$")
class SharedExpenseIn(BaseModel):
    description: str=Field(min_length=1,max_length=200)
    amount: Decimal=Field(gt=0,max_digits=14,decimal_places=2)
    paid_by: str
    split_user_ids: list[str]=Field(min_length=1,max_length=50)
    currency: str=Field(default="INR",pattern="^[A-Z]{3}$")

@router.post("/shared/groups",status_code=201)
def create_group(data:GroupIn,ctx=Depends(get_supabase_context)):
    user,db=ctx
    rows=db.insert("shared_expense_groups",{"owner_id":user.id,"name":data.name,"currency":data.currency})
    return rows[0]
@router.post("/shared/groups/{group_id}/expenses",status_code=201)
def create_shared_expense(group_id:str,data:SharedExpenseIn,ctx=Depends(get_supabase_context)):
    user,db=ctx
    group=db.select("shared_expense_groups",{"select":"id,currency,owner_id","id":f"eq.{group_id}","owner_id":f"eq.{user.id}","limit":"1"})
    if not group: raise HTTPException(404,"Group not found")
    participants=db.select("shared_expense_members",{"select":"user_id","group_id":f"eq.{group_id}","limit":"100"})
    allowed={user.id}|{x["user_id"] for x in participants}
    if data.paid_by not in allowed or not set(data.split_user_ids).issubset(allowed): raise HTTPException(403,"Payer and split participants must be group members")
    if len(set(data.split_user_ids))!=len(data.split_user_ids): raise HTTPException(422,"Duplicate split participant")
    amount_minor=int((data.amount*100).quantize(Decimal("1")))
    share,rem=divmod(amount_minor,len(data.split_user_ids))
    splits=[{"user_id":uid,"share_minor":share+(1 if i<rem else 0)} for i,uid in enumerate(data.split_user_ids)]
    rows=db.insert("shared_expenses",{"group_id":group_id,"created_by":user.id,"description":data.description,"amount_minor":amount_minor,"currency":data.currency,"paid_by":data.paid_by,"splits":splits})
    return rows[0]
@router.post("/shared/groups/{group_id}/members",status_code=201)
def add_group_member(group_id:str, payload:dict, ctx=Depends(get_supabase_context)):
    user,db=ctx
    target=payload.get("user_id")
    if not target: raise HTTPException(422,"user_id is required")
    group=db.select("shared_expense_groups",{"select":"id","id":f"eq.{group_id}","owner_id":f"eq.{user.id}","limit":"1"})
    if not group: raise HTTPException(404,"Group not found")
    rows=db.insert("shared_expense_members",{"group_id":group_id,"user_id":target,"role":payload.get("role","member")})
    return rows[0]

@router.get("/shared/groups")
def list_groups(ctx=Depends(get_supabase_context)):
    user,db=ctx
    return {"groups":db.select("shared_expense_groups",{"select":"*","owner_id":f"eq.{user.id}","order":"created_at.desc"})}

class PushTokenIn(BaseModel):
    expo_push_token: str = Field(min_length=10,max_length=512)
    platform: Literal["ios","android"]

@router.post("/notifications/device-token",status_code=201)
def register_push_token(data:PushTokenIn,ctx=Depends(get_supabase_context)):
    user,db=ctx
    rows=db.insert("push_device_tokens",{"user_id":user.id,"expo_push_token":data.expo_push_token,"platform":data.platform})
    return {"registered":True,"id":rows[0]["id"] if rows else None}

# Browser Web Push uses the W3C Push API and VAPID; it is separate from Expo tokens.
@router.get("/notifications/push-config")
def browser_push_config(ctx=Depends(get_supabase_context)):
    if not settings.VAPID_PUBLIC_KEY or not settings.VAPID_PRIVATE_KEY:
        return {"configured":False,"public_key":None,"reason":"The API administrator must configure VAPID_PUBLIC_KEY and VAPID_PRIVATE_KEY."}
    return {"configured":True,"public_key":settings.VAPID_PUBLIC_KEY}

class WebPushSubscriptionIn(BaseModel):
    subscription: dict
    user_agent: str | None = Field(default=None,max_length=500)

@router.post("/notifications/push-subscriptions",status_code=201)
def save_browser_push_subscription(data:WebPushSubscriptionIn,ctx=Depends(get_supabase_context)):
    user,db=ctx
    sub=data.subscription
    endpoint=sub.get("endpoint")
    keys=sub.get("keys") or {}
    if not isinstance(endpoint,str) or not endpoint.startswith("https://") or not isinstance(keys.get("p256dh"),str) or not isinstance(keys.get("auth"),str):
        raise HTTPException(422,"Invalid browser push subscription.")
    rows=db.select("web_push_subscriptions",{"select":"id","user_id":f"eq.{user.id}","endpoint":f"eq.{endpoint}","limit":"1"})
    values={"user_id":user.id,"endpoint":endpoint,"subscription":sub,"user_agent":data.user_agent}
    if rows:
        db.update("web_push_subscriptions",{"id":f"eq.{rows[0]['id']}","user_id":f"eq.{user.id}"},values)
    else:
        db.insert("web_push_subscriptions",values)
    return {"registered":True}

class WebPushUnsubscribeIn(BaseModel):
    endpoint: str = Field(min_length=10,max_length=2048)

@router.delete("/notifications/push-subscriptions")
def remove_browser_push_subscription(data:WebPushUnsubscribeIn,ctx=Depends(get_supabase_context)):
    user,db=ctx
    db.delete("web_push_subscriptions",{"user_id":f"eq.{user.id}","endpoint":f"eq.{data.endpoint}"})
    return {"removed":True}

@router.post("/notifications/push-test")
def send_browser_push_test(ctx=Depends(get_supabase_context)):
    user,db=ctx
    if not settings.VAPID_PUBLIC_KEY or not settings.VAPID_PRIVATE_KEY:
        raise HTTPException(503,"Browser push is not configured on the API. Set VAPID_PUBLIC_KEY and VAPID_PRIVATE_KEY.")
    try:
        from pywebpush import webpush, WebPushException
    except ImportError as exc:
        raise HTTPException(503,"The API is missing the pywebpush package. Install backend requirements and restart it.") from exc
    rows=db.select("web_push_subscriptions",{"select":"id,endpoint,subscription","user_id":f"eq.{user.id}","limit":"20"})
    if not rows:
        raise HTTPException(404,"No browser subscription is registered for this account and browser.")
    delivered=0
    expired=[]
    for row in rows:
        try:
            webpush(subscription_info=row["subscription"],data=json.dumps({"title":"SmartSpend AI","body":"Push notifications are working on this device.","url":"/","tag":"smartspend-push-test"}),vapid_private_key=settings.VAPID_PRIVATE_KEY,vapid_claims={"sub":settings.VAPID_SUBJECT})
            delivered+=1
        except WebPushException as exc:
            status=getattr(getattr(exc,"response",None),"status_code",None)
            if status in (404,410):
                expired.append(row["id"])
            else:
                raise HTTPException(502,"Push service rejected the test notification. Check the VAPID keys and browser subscription.") from exc
    for subscription_id in expired:
        db.delete("web_push_subscriptions",{"id":f"eq.{subscription_id}","user_id":f"eq.{user.id}"})
    if not delivered:
        raise HTTPException(410,"The browser subscription expired. Enable push notifications again.")
    return {"delivered":delivered,"message":"Test push sent to this browser."}

class ExplainIn(BaseModel):
    features: dict[str,float]
    baseline: float
    prediction: float
    feature_labels: dict[str,str]={}
@router.post("/ml/explain")
def explain(data:ExplainIn,ctx=Depends(get_supabase_context)):
    # Generic additive attribution explanation; only valid when caller supplies a model's local contributions.
    contributions=[{"feature":data.feature_labels.get(k,k.replace("_"," ").title()),"contribution":v} for k,v in data.features.items()]
    contributions.sort(key=lambda x:abs(x["contribution"]),reverse=True)
    total=sum(x["contribution"] for x in contributions)
    if abs((data.baseline+total)-data.prediction)>max(.01,abs(data.prediction)*.05):
        raise HTTPException(422,"Feature contributions do not reconcile to the supplied prediction. Provide local additive attributions from the model.")
    return {"baseline":data.baseline,"prediction":data.prediction,"contributions":contributions,"method":"Model-supplied local additive attributions (SHAP-compatible output)","note":"No SHAP values are fabricated. Integrate shap.TreeExplainer/Explainer with the selected trained model to produce these contributions."}
