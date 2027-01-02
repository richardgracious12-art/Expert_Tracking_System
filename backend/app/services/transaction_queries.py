"""Pure transaction-list query planning and result shaping.

This module intentionally has no FastAPI or Supabase dependency. HTTP parsing,
authorization, and persistence remain in the router/adapter; deterministic
filter and pagination rules live here for independent testing.
"""
from collections.abc import Callable, Mapping, Sequence
from decimal import Decimal
from typing import Any


def build_transaction_query_params(
    *,
    transaction_type: str | None = None,
    account_id: str | None = None,
    category_id: str | None = None,
    search: str | None = None,
    start_date: Any = None,
    end_date: Any = None,
    sort_by: str = "date",
    sort_direction: str = "desc",
) -> dict[str, str]:
    """Build the persistence-neutral filter dictionary expected by SupabaseREST."""
    order_field = "amount_minor" if sort_by == "amount" else ("date" if sort_by == "category" else sort_by)
    if sort_by == "date":
        order = f"date.{sort_direction},created_at.{sort_direction},id.{sort_direction}"
    elif sort_by == "amount":
        order = f"amount_minor.{sort_direction},date.desc,created_at.desc,id.desc"
    elif sort_by == "created_at":
        order = f"created_at.{sort_direction},id.{sort_direction}"
    else:
        order = f"{order_field}.{sort_direction}"
    params = {"order": order}
    if transaction_type:
        params["type"] = f"eq.{transaction_type}"
    if account_id:
        params["account_id"] = f"eq.{account_id}"
    if category_id:
        params["category_id"] = f"eq.{category_id}"
    # A dictionary can only carry one value for a key. When both bounds are
    # present, combine them in a PostgREST `and` expression so neither bound
    # silently overwrites the other. Keep the simple `date` filter for the
    # one-sided cases to preserve the existing query contract.
    if start_date and end_date:
        if start_date > end_date:
            raise ValueError("start_date must be on or before end_date")
        params["and"] = (
            f"(date.gte.{start_date.isoformat()},date.lte.{end_date.isoformat()})"
        )
    elif start_date:
        params["date"] = f"gte.{start_date.isoformat()}"
    elif end_date:
        params["date"] = f"lte.{end_date.isoformat()}"
    if search:
        params["or"] = f"(description.ilike.*{search}*,merchant.ilike.*{search}*)"
    return params


def shape_transaction_page(
    rows: Sequence[Mapping[str, Any]],
    *,
    page: int,
    per_page: int,
    sort_by: str = "date",
    sort_direction: str = "desc",
    category_names: Mapping[str, str] | None = None,
    min_amount: Decimal | None = None,
    max_amount: Decimal | None = None,
    to_minor: Callable[[Decimal], int],
) -> tuple[list[Mapping[str, Any]], int]:
    """Apply logical-transfer filtering, optional sorting/ranges and pagination."""
    shaped = [
        row for row in rows
        if not (row.get("type") == "transfer" and (row.get("description") or "").startswith("Transfer from "))
    ]
    if sort_by == "category":
        names = category_names or {}
        shaped.sort(key=lambda row: names.get(row.get("category_id"), ""), reverse=sort_direction == "desc")
    if min_amount is not None:
        threshold = to_minor(min_amount)
        shaped = [row for row in shaped if int(row["amount_minor"]) >= threshold]
    if max_amount is not None:
        threshold = to_minor(max_amount)
        shaped = [row for row in shaped if int(row["amount_minor"]) <= threshold]
    total = len(shaped)
    start = (page - 1) * per_page
    return shaped[start:start + per_page], total
