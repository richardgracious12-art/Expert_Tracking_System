from datetime import date as Date, timedelta
from fastapi import APIRouter, Depends, Query
from app.integrations.supabase import get_supabase_context
from app.ai.forecasting import forecast_spending, detect_anomalies

router = APIRouter(prefix="/ai/financial-intelligence", tags=["AI forecasting and unusual activity"])

def _user_transactions(client, user_id, start: Date, end: Date):
    return client.select("transactions", {
        "select":"date,amount_minor,type,merchant,description",
        "user_id":f"eq.{user_id}",
        "type":"eq.expense",
        "date":f"gte.{(start-timedelta(days=180)).isoformat()}",
        "order":"date.asc",
        "limit":"5000"
    })

@router.get("/forecast")
def spending_forecast(months:int=Query(3,ge=1,le=3),ctx=Depends(get_supabase_context)):
    user,client=ctx
    today=Date.today()
    rows=_user_transactions(client,user.id,today-timedelta(days=180),today)
    return forecast_spending(rows,months,today)

@router.get("/anomalies")
def unusual_activity(days:int=Query(30,ge=1,le=90),ctx=Depends(get_supabase_context)):
    user,client=ctx
    today=Date.today()
    rows=_user_transactions(client,user.id,today-timedelta(days=180),today)
    return detect_anomalies(rows,days,today)
