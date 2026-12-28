from datetime import date, timedelta
from app.ai.forecasting import forecast_spending, detect_anomalies

def rows_for(days=100, amount=1000):
    today=date(2026,12,23)
    return [{"date":(today-timedelta(days=i)).isoformat(),"amount_minor":amount,"type":"expense","merchant":"Grocer","description":"groceries"} for i in range(days)]

def test_forecast_requires_history():
    result=forecast_spending(rows_for(20),3,date(2026,12,23))
    assert result["available"] is False

def test_forecast_returns_one_to_three_months():
    result=forecast_spending(rows_for(100),3,date(2026,12,23))
    assert result["available"] is True
    assert len(result["forecast"]) == 3
    assert result["method"] == "30-day moving-average baseline"

def test_anomaly_detects_large_personal_expense():
    rows=rows_for(60,1000)
    rows.append({"date":"2026-12-23","amount_minor":10000,"type":"expense","merchant":"Grocer","description":"large purchase"})
    result=detect_anomalies(rows,30,date(2026,12,23))
    assert result["available"] is True
    assert any(a["description"]=="large purchase" for a in result["anomalies"])

def test_anomaly_insufficient_history():
    result=detect_anomalies(rows_for(5),30,date(2026,12,23))
    assert result["available"] is False
