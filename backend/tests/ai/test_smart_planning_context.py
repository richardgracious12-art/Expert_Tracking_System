from datetime import date, timedelta
from app.ai.assistant import build_ai_planning_context


def test_planning_context_uses_only_observed_categories_and_user_records():
    today = date(2026, 12, 24)
    rows = []
    for offset in range(90):
        rows.append({
            "date": (today - timedelta(days=offset)).isoformat(),
            "amount_minor": 10000,
            "type": "expense",
            "currency": "INR",
            "category_name": "Groceries" if offset % 2 else "Transport",
        })
    rows.append({"date": today.isoformat(), "amount_minor": 250000, "type": "income", "currency": "INR"})
    context = build_ai_planning_context(
        rows,
        budgets=[{"name": "Food", "category_name": "Groceries", "amount_minor": 500000, "currency": "INR", "period": "monthly", "start_date": "2026-12-01"}],
        goals=[{"title": "Emergency fund", "target_amount_minor": 1000000, "current_amount_minor": 250000, "currency": "INR", "target_date": "2027-12-01"}],
        today=today,
    )
    categories = context["category_monthly_baselines_by_currency"]["INR"]
    assert {item["category"] for item in categories} == {"Groceries", "Transport"}
    assert categories[0]["average_monthly_spend"] == "1,500.00"
    assert context["existing_budgets"][0]["amount"] == "5,000.00"
    assert context["savings_goals"][0]["remaining_amount"] == "7,500.00"
    assert context["monthly_income_baselines_by_currency"]["INR"]["average_monthly_income"] == "833.33"
    goal_advice = next(item for item in context["data_based_recommendations"] if item["type"] == "savings_goal_pace")
    assert goal_advice["suggested_monthly_contribution"] == "625.00"
    assert "not a budget that has been created" in context["important_limits"][0]


def test_planning_context_does_not_mix_currencies():
    today = date(2026, 12, 24)
    rows = [
        {"date": today.isoformat(), "amount_minor": 10000, "type": "expense", "currency": "INR", "category_name": "Food"},
        {"date": today.isoformat(), "amount_minor": 20000, "type": "expense", "currency": "USD", "category_name": "Food"},
    ]
    context = build_ai_planning_context(rows, today=today)
    assert set(context["category_monthly_baselines_by_currency"]) == {"INR", "USD"}
    assert context["spending_forecast"]["available"] is False
