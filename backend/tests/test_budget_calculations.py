from datetime import date

import pytest

from app.services.budget_calculations import (
    build_budget_status,
    calculate_budget_spent_minor,
    period_end,
)


def test_period_end_handles_month_boundaries_and_leap_years():
    assert period_end(date(2024, 2, 1), "monthly") == date(2024, 2, 29)
    assert period_end(date(2025, 2, 1), "monthly") == date(2025, 2, 28)
    assert period_end(date(2025, 12, 1), "yearly") == date(2025, 12, 31)


def test_explicit_period_end_takes_precedence():
    explicit = date(2025, 4, 17)
    assert period_end(date(2025, 4, 1), "monthly", explicit) == explicit


def test_budget_spend_applies_date_category_and_refund_rules():
    rows = [
        {"date": "2025-04-02", "category_id": "food", "type": "expense", "amount_minor": 5000},
        {"date": "2025-04-03", "category_id": "food", "type": "refund", "amount_minor": 1200},
        {"date": "2025-04-04", "category_id": "travel", "type": "expense", "amount_minor": 9000},
        {"date": "2025-05-01", "category_id": "food", "type": "expense", "amount_minor": 7000},
    ]
    assert calculate_budget_spent_minor(
        rows, {"category_id": "food"}, date(2025, 4, 1), date(2025, 4, 30)
    ) == 3800


def test_budget_spend_never_becomes_negative():
    rows = [{"date": "2025-04-03", "category_id": None, "type": "refund", "amount_minor": 500}]
    assert calculate_budget_spent_minor(
        rows, {"category_id": None}, date(2025, 4, 1), date(2025, 4, 30)
    ) == 0


def test_budget_status_reports_thresholds_and_remaining_amount():
    status = build_budget_status(
        spent_minor=8500, limit_minor=10000, warning_thresholds=[50, 75, 90]
    )
    assert status == {
        "spent_minor": 8500,
        "remaining_minor": 1500,
        "percentage": 85.0,
        "is_over_budget": False,
        "triggered_thresholds": [50, 75],
    }


def test_budget_status_rejects_invalid_limit():
    with pytest.raises(ValueError, match="greater than zero"):
        build_budget_status(spent_minor=0, limit_minor=0, warning_thresholds=[])
