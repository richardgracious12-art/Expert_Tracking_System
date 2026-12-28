"""Pure budget-period and ledger aggregation rules.

Database access and user authorization stay in the financial-module router;
this service owns deterministic budget calculations and can be tested without
FastAPI or Supabase.
"""
from __future__ import annotations

from datetime import date, timedelta
from typing import Any, Iterable, Mapping


def period_end(start: date, period: str, explicit_end: date | None = None) -> date:
    """Resolve the inclusive end date for a budget period."""
    if explicit_end is not None:
        return explicit_end
    if period == "daily":
        return start
    if period == "weekly":
        return start + timedelta(days=6)
    if period == "monthly":
        return (start.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
    if period == "quarterly":
        return start + timedelta(days=89)
    if period == "yearly":
        return start.replace(month=12, day=31)
    if period == "custom":
        return date.today()
    raise ValueError(f"Unsupported budget period: {period}")


def calculate_budget_spent_minor(
    transactions: Iterable[Mapping[str, Any]],
    budget: Mapping[str, Any],
    start: date,
    end: date,
) -> int:
    """Calculate net expense consumption, with refunds reducing spending."""
    category_id = budget.get("category_id")
    spent = 0
    for transaction in transactions:
        transaction_date = date.fromisoformat(str(transaction["date"])[:10])
        if transaction_date < start or transaction_date > end:
            continue
        if category_id is not None and transaction.get("category_id") != category_id:
            continue
        kind = transaction.get("type")
        amount = int(transaction["amount_minor"])
        if kind == "expense":
            spent += amount
        elif kind == "refund":
            spent -= amount
    return max(0, spent)


def build_budget_status(
    *, spent_minor: int, limit_minor: int, warning_thresholds: Iterable[int]
) -> dict[str, Any]:
    """Build consistent budget status fields from integer minor units."""
    if limit_minor <= 0:
        raise ValueError("Budget limit must be greater than zero")
    percentage = round(spent_minor / limit_minor * 100, 2)
    return {
        "spent_minor": spent_minor,
        "remaining_minor": max(0, limit_minor - spent_minor),
        "percentage": percentage,
        "is_over_budget": spent_minor > limit_minor,
        "triggered_thresholds": [
            threshold for threshold in warning_thresholds if percentage >= threshold
        ],
    }
