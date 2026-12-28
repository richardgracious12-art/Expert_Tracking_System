from decimal import Decimal

from app.services.transaction_presenter import serialize_transaction


def test_transfer_debit_projection_resolves_destination_from_pair():
    result = serialize_transaction(
        {"id": "debit", "type": "transfer", "description": "Transfer to Savings",
         "amount_minor": 12500, "date": "2026-12-27", "account_id": "checking",
         "currency": "INR"},
        {"account_id": "savings"},
    )
    assert result["amount"] == Decimal("125.00")
    assert result["source_account_id"] == "checking"
    assert result["dest_account_id"] == "savings"


def test_transfer_credit_projection_resolves_source_from_pair():
    result = serialize_transaction(
        {"id": "credit", "type": "transfer", "description": "Transfer from Checking",
         "amount_minor": 12500, "date": "2026-12-27", "account_id": "savings",
         "currency": "INR"},
        {"account_id": "checking"},
    )
    assert result["source_account_id"] == "checking"
    assert result["dest_account_id"] == "savings"
