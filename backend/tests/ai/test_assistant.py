from datetime import date, timedelta
from app.ai.assistant import answer_financial_question

def sample_rows():
    today = date(2026, 12, 23)
    return [
        {"date": (today-timedelta(days=i)).isoformat(), "amount_minor": 12500+i*100, "type": "expense", "category_name": "Groceries" if i%2 else "Transport"}
        for i in range(1, 16)
    ] + [{"date": today.isoformat(), "amount_minor": 250000, "type": "income"}]

def test_assistant_uses_user_transaction_data():
    result = answer_financial_question("where did I spend most?", sample_rows(), date(2026,12,23))
    assert result["data_available"] is True
    assert "last 30 days" in result["answer"]
    assert result["metrics"][2]["count"] == 16

def test_assistant_handles_empty_history():
    result = answer_financial_question("how much did I spend?", [], date(2026,12,23))
    assert result["data_available"] is False

def test_assistant_compares_months_without_overclaiming():
    result = answer_financial_question("compare this month with last month", sample_rows(), date(2026,12,23))
    assert "no previous-month expense history" in result["answer"]


def test_financial_context_calculates_today_in_major_units():
    from app.ai.assistant import build_financial_context
    today = date(2026, 12, 23)
    rows = [
        {"date": "2026-12-23", "amount_minor": 125000, "type": "expense", "currency": "INR", "category_name": "Food"},
        {"date": "2026-12-22", "amount_minor": 50000, "type": "expense", "currency": "INR", "category_name": "Travel"},
        {"date": "2026-12-23", "amount_minor": 250000, "type": "income", "currency": "INR"},
    ]
    context = build_financial_context(rows, today)
    today_totals = context["period_summaries"]["today"]["totals_by_currency"]["INR"]
    assert today_totals["expenses"] == 1250.0
    assert today_totals["income"] == 2500.0
    assert today_totals["transaction_count"] == 2
    assert context["period_summaries"]["today"]["expense_categories_by_currency"]["INR"]["Food"] == 1250.0
