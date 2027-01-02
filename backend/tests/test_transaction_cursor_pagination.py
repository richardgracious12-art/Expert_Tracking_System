from types import SimpleNamespace
from app.transactions.router import _encode_transaction_cursor, _decode_transaction_cursor


def test_cursor_round_trip_keeps_unique_id_tiebreaker():
    row = {"date": "2027-01-01", "created_at": "2027-01-01T10:00:00Z", "id": "txn-002"}
    assert _decode_transaction_cursor(_encode_transaction_cursor(row)) == row


def test_equal_timestamp_cursor_filter_uses_date_created_at_and_unique_id():
    from app.transactions.router import list_transactions

    rows = [
        {"id": "txn-003", "user_id": "u1", "type": "expense", "amount_minor": 300, "date": "2027-01-01", "created_at": "2027-01-01T10:00:00Z", "description": "C", "account_id": "a1", "currency": "INR"},
        {"id": "txn-002", "user_id": "u1", "type": "expense", "amount_minor": 200, "date": "2027-01-01", "created_at": "2027-01-01T10:00:00Z", "description": "B", "account_id": "a1", "currency": "INR"},
        {"id": "txn-001", "user_id": "u1", "type": "expense", "amount_minor": 100, "date": "2027-01-01", "created_at": "2027-01-01T10:00:00Z", "description": "A", "account_id": "a1", "currency": "INR"},
    ]

    class Client:
        def __init__(self): self.calls = []
        def select_page(self, table, params, *, offset, limit):
            self.calls.append((params, offset, limit))
            if "and" not in params:
                return rows[:limit], len(rows)
            cursor_filter = params["and"]
            assert "date.lt.2027-01-01" in cursor_filter
            assert "created_at.lt.2027-01-01T10:00:00Z" in cursor_filter
            assert "id.lt.txn-002" in cursor_filter
            return [rows[2]], len(rows)
        def select(self, table, params): return []

    client = Client()
    ctx = (SimpleNamespace(id="u1"), client)
    common = dict(page=1, per_page=2, transaction_type=None, account_id=None, category_id=None, search=None, start_date=None, end_date=None, min_amount=None, max_amount=None, sort_by="date", sort_direction="desc")
    first = list_transactions(**common, ctx=ctx)
    assert [r["id"] for r in first["transactions"]] == ["txn-003", "txn-002"]
    assert first["next_cursor"]
    second = list_transactions(**common, cursor=first["next_cursor"], ctx=ctx)
    assert [r["id"] for r in second["transactions"]] == ["txn-001"]
    combined = [r["id"] for r in first["transactions"] + second["transactions"]]
    assert combined == ["txn-003", "txn-002", "txn-001"]
    assert len(combined) == len(set(combined)) == 3
    assert client.calls[0][0]["order"] == "date.desc,created_at.desc,id.desc"
