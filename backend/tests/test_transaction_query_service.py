from decimal import Decimal
from datetime import date

from app.services.transaction_queries import (
    build_transaction_query_params,
    shape_transaction_page,
)


def _minor(value):
    return int(Decimal(str(value)) * 100)


def test_build_query_params_maps_sort_and_filters():
    params = build_transaction_query_params(
        transaction_type="expense",
        account_id="acct-1",
        category_id="food",
        search="lunch",
        start_date=date(2026, 1, 1),
        end_date=date(2026, 1, 31),
        sort_by="amount",
        sort_direction="asc",
    )
    assert params == {
        "order": "amount_minor.asc,date.desc,created_at.desc,id.desc",
        "type": "eq.expense",
        "account_id": "eq.acct-1",
        "category_id": "eq.food",
        "and": "(date.gte.2026-01-01,date.lte.2026-01-31)",
        "or": "(description.ilike.*lunch*,merchant.ilike.*lunch*)",
    }


def test_shape_page_hides_transfer_credit_leg_filters_and_paginates():
    rows = [
        {"id": "a", "type": "expense", "description": "Lunch", "amount_minor": 1200, "category_id": "food"},
        {"id": "b", "type": "transfer", "description": "Transfer to savings", "amount_minor": 5000, "category_id": None},
        {"id": "c", "type": "transfer", "description": "Transfer from checking", "amount_minor": 5000, "category_id": None},
        {"id": "d", "type": "income", "description": "Salary", "amount_minor": 10000, "category_id": "income"},
    ]
    page, total = shape_transaction_page(
        rows,
        page=1,
        per_page=1,
        min_amount=Decimal("10"),
        max_amount=Decimal("100"),
        to_minor=_minor,
    )
    assert total == 3
    assert [row["id"] for row in page] == ["a"]


def test_shape_page_sorts_by_category_name_preserving_empty_category_order():
    rows = [
        {"id": "z", "type": "expense", "description": "x", "amount_minor": 100, "category_id": None},
        {"id": "b", "type": "expense", "description": "x", "amount_minor": 100, "category_id": "b"},
        {"id": "a", "type": "expense", "description": "x", "amount_minor": 100, "category_id": "a"},
    ]
    page, total = shape_transaction_page(
        rows,
        page=1,
        per_page=10,
        sort_by="category",
        sort_direction="asc",
        category_names={"a": "food", "b": "bills"},
        to_minor=_minor,
    )
    assert total == 3
    assert [row["id"] for row in page] == ["z", "b", "a"]


def test_empty_page_and_out_of_range_page_are_stable():
    page, total = shape_transaction_page([], page=3, per_page=20, to_minor=_minor)
    assert page == []
    assert total == 0


def test_build_query_params_preserves_start_only_and_end_only_date_filters():
    start = date(2026, 1, 1)
    end = date(2026, 1, 31)
    assert build_transaction_query_params(start_date=start)["date"] == "gte.2026-01-01"
    assert build_transaction_query_params(end_date=end)["date"] == "lte.2026-01-31"


def test_build_query_params_rejects_reversed_date_range():
    start = date(2026, 2, 1)
    end = date(2026, 1, 31)
    try:
        build_transaction_query_params(start_date=start, end_date=end)
    except ValueError as exc:
        assert "on or before" in str(exc)
    else:
        raise AssertionError("Expected reversed date range to be rejected")
