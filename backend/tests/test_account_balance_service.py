from decimal import Decimal

from app.services.account_balances import calculate_account_balance, serialize_account


def test_balance_projection_applies_income_expense_refund_and_transfers():
    account = {"id": "checking", "name": "Checking", "type": "bank", "currency": "INR", "balance_minor": 10000, "is_archived": False}
    transactions = [
        {"account_id": "checking", "type": "income", "amount_minor": 5000},
        {"account_id": "checking", "type": "expense", "amount_minor": 2000},
        {"account_id": "checking", "type": "refund", "amount_minor": 500},
        {"account_id": "checking", "type": "transfer", "description": "Transfer to Savings", "amount_minor": 1000},
        {"account_id": "checking", "type": "transfer", "description": "Transfer from Wallet", "amount_minor": 250},
        {"account_id": "other", "type": "income", "amount_minor": 999999},
    ]
    assert calculate_account_balance(account, transactions) == Decimal("127.50")


def test_account_serialization_keeps_opening_balance_separate():
    account = {"id": "a", "name": "Card", "type": "card", "currency": "INR", "balance_minor": 25000, "is_archived": False}
    result = serialize_account(account, [{"account_id": "a", "type": "expense", "amount_minor": 1250}])
    assert result["account_type"] == "credit_card"
    assert result["opening_balance"] == Decimal("250.00")
    assert result["balance"] == Decimal("237.50")


def test_batch_balance_projection_matches_individual_projection_and_ignores_unknown_accounts():
    from app.services.account_balances import calculate_account_balances

    accounts = [
        {"id": "checking", "balance_minor": 10000},
        {"id": "savings", "balance_minor": 50000},
    ]
    transactions = [
        {"account_id": "checking", "type": "expense", "amount_minor": 2500},
        {"account_id": "savings", "type": "income", "amount_minor": 7500},
        {"account_id": "checking", "type": "transfer", "description": "Transfer to Savings", "amount_minor": 1000},
        {"account_id": "missing", "type": "income", "amount_minor": 999999},
    ]

    projected = calculate_account_balances(accounts, transactions)
    assert projected == {"checking": Decimal("65.00"), "savings": Decimal("575.00")}
    assert projected["checking"] == calculate_account_balance(accounts[0], transactions)
    assert projected["savings"] == calculate_account_balance(accounts[1], transactions)
