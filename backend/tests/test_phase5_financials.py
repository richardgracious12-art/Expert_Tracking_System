from datetime import date
from app.financial_modules import _budget_spent, _period_end


class FakeClient:
    def __init__(self, rows):
        self.rows = rows
        self.last_table = None
        self.last_params = None

    def select(self, table, params):
        self.last_table = table
        self.last_params = params
        return self.rows


def test_budget_spent_nets_refunds_and_ignores_out_of_period_transactions():
    client = FakeClient([
        {"amount_minor": 10000, "type": "expense", "date": "2026-12-05", "category_id": "food"},
        {"amount_minor": 2500, "type": "refund", "date": "2026-12-10", "category_id": "food"},
        {"amount_minor": 5000, "type": "expense", "date": "2026-12-20", "category_id": "food"},
    ])
    spent = _budget_spent(
        client,
        "user-1",
        {"category_id": "food"},
        date(2026, 12, 1),
        date(2026, 12, 15),
    )
    assert spent == 7500
    assert client.last_table == "transactions"
    assert client.last_params["type"] == "in.(expense,refund)"


def test_budget_spent_returns_zero_when_refunds_exceed_expenses():
    client = FakeClient([
        {"amount_minor": 1000, "type": "expense", "date": "2026-12-05", "category_id": "food"},
        {"amount_minor": 1500, "type": "refund", "date": "2026-12-10", "category_id": "food"},
    ])
    assert _budget_spent(client, "user-1", {}, date(2026, 12, 1), date(2026, 12, 31)) == 0


def test_period_end_monthly_uses_calendar_month_end():
    assert _period_end(date(2026, 2, 12), "monthly", None) == date(2026, 2, 28)
