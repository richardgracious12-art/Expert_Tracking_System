"""Per-user spending forecast and unusual-activity review utilities."""
from __future__ import annotations
from collections import defaultdict
from datetime import date, timedelta
from statistics import median
from math import sqrt
from typing import Iterable

def _expense_rows(rows: Iterable[dict]) -> list[dict]:
    out=[]
    for r in rows:
        if r.get("type") != "expense": continue
        try:
            d=date.fromisoformat(str(r.get("date"))[:10])
            amount=int(r.get("amount_minor") or 0)
        except (ValueError,TypeError): continue
        if amount > 0: out.append({"date":d,"amount_minor":amount,"merchant":(r.get("merchant") or "").strip(),"description":(r.get("description") or "").strip()})
    return sorted(out,key=lambda x:x["date"])

def daily_series(rows: Iterable[dict], end_date: date | None=None, history_days: int=180):
    end=end_date or date.today()
    start=end-timedelta(days=history_days-1)
    totals=defaultdict(int)
    for r in _expense_rows(rows):
        if start <= r["date"] <= end: totals[r["date"]]+=r["amount_minor"]
    return [totals[start+timedelta(days=i)] for i in range(history_days)]

def _backtest(values:list[int], horizon:int=30):
    # Expanding-origin chronological validation; predict next 30 days using
    # the preceding 30-day mean, never using observations from the future.
    errors=[]
    for origin in range(30, len(values)-horizon+1, horizon):
        baseline=sum(values[origin-30:origin])/30
        actual=sum(values[origin:origin+horizon])
        errors.append(actual-baseline*horizon)
    if not errors: return None
    mae=sum(abs(e) for e in errors)/len(errors)
    rmse=sqrt(sum(e*e for e in errors)/len(errors))
    return {"mae_minor":round(mae),"rmse_minor":round(rmse),"backtest_windows":len(errors)}

def forecast_spending(rows:list[dict], months:int=3, end_date:date|None=None):
    if not 1 <= months <= 3: raise ValueError("months must be between 1 and 3")
    end=end_date or date.today()
    expenses=_expense_rows(rows)
    first=min((r["date"] for r in expenses),default=end)
    days=(end-first).days+1
    if len(expenses)<10 or days<60:
        return {"available":False,"reason":"Add at least 60 days of expense history and 10 expense transactions to generate a useful forecast.","minimum_history_days":60,"observed_history_days":max(days,0),"expense_transactions":len(expenses),"currency_minor_unit":"INR"}
    values=daily_series(rows,end,180)
    # Last 30-day mean is the transparent moving-average baseline.
    daily_mean=sum(values[-30:])/30
    monthly_minor=daily_mean*30
    # Residual scale from chronological 30-day rolling windows.
    errors=[]
    for i in range(30,len(values)-29):
        predicted=sum(values[i-30:i])
        actual=sum(values[i:i+30])
        errors.append(actual-predicted)
    residual=median([abs(x) for x in errors]) if errors else monthly_minor*0.25
    validation=_backtest(values,30)
    periods=[]
    for offset in range(months):
        start=(end.replace(day=1)+timedelta(days=32*offset)).replace(day=1)
        if offset==0: start=end+timedelta(days=1)
        next_month=(start.replace(day=28)+timedelta(days=4)).replace(day=1)
        period_days=(next_month-start).days
        estimate=daily_mean*period_days
        spread=max(residual, estimate*0.15)
        periods.append({"month":start.strftime("%Y-%m"),"estimated_expense_minor":round(estimate),"lower_minor":round(max(0,estimate-spread)),"upper_minor":round(estimate+spread)})
    return {"available":True,"method":"30-day moving-average baseline","horizon_months":months,"history_days":days,"expense_transactions":len(expenses),"forecast":periods,"validation":validation,"interval_note":"Illustrative 80% planning range based on historical rolling absolute errors; not a guaranteed prediction.","currency_minor_unit":"INR"}

def detect_anomalies(rows:list[dict], days:int=30, end_date:date|None=None):
    if not 1<=days<=90: raise ValueError("days must be between 1 and 90")
    end=end_date or date.today()
    expenses=_expense_rows(rows)
    history_start=end-timedelta(days=180)
    history=[r for r in expenses if history_start<=r["date"]<end]
    recent=[r for r in expenses if end-timedelta(days=days-1)<=r["date"]<=end]
    if len(history)<10:
        return {"available":False,"reason":"At least 10 historical expense transactions are needed to establish your usual pattern.","historical_transactions":len(history),"anomalies":[],"days":days}
    amounts=[r["amount_minor"] for r in history]
    typical=median(amounts)
    deviations=[abs(x-typical) for x in amounts]
    mad=median(deviations) or max(typical*0.1,1)
    merchants={r["merchant"].casefold() for r in history if r["merchant"]}
    alerts=[]
    for r in recent:
        robust_z=0.6745*(r["amount_minor"]-typical)/mad
        reasons=[]
        if r["amount_minor"] >= max(typical*3,typical+6*mad): reasons.append(f"Amount is {r['amount_minor']/max(typical,1):.1f}× your historical median expense.")
        if r["merchant"] and r["merchant"].casefold() not in merchants and len(merchants)>=3: reasons.append("This merchant has not appeared in your previous 180 days of expenses.")
        if reasons:
            alerts.append({"date":r["date"].isoformat(),"description":r["description"] or r["merchant"] or "Expense","merchant":r["merchant"] or None,"amount_minor":r["amount_minor"],"robust_amount_score":round(robust_z,2),"reasons":reasons,"label":"Unusual for you — please review"})
    return {"available":True,"days":days,"historical_transactions":len(history),"typical_expense_minor":round(typical),"anomalies":alerts,"disclaimer":"These are review prompts based on your own history, not fraud or security determinations."}
