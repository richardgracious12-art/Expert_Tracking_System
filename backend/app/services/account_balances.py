"""Account balance projection rules.

This module deliberately contains no FastAPI or database-client dependencies.
Routers remain responsible for authorization and data access; this service owns
only the deterministic ledger-to-balance projection.
"""
from collections.abc import Iterable, Mapping
from decimal import Decimal
from typing import Any

from app.integrations.supabase import minor_to_money


def calculate_account_balance(account: Mapping[str, Any], transactions: Iterable[Mapping[str, Any]]) -> Decimal:
    """Return an account's current balance from its opening balance and ledger.

    Transfer direction is determined by the persisted transfer description for
    compatibility with the existing ledger representation. Only entries for
    this account affect the projection.
    """
    account_id = account["id"]
    balance = minor_to_money(account.get("balance_minor", 0))
    for transaction in transactions:
        if transaction.get("account_id") != account_id:
            continue
        amount = minor_to_money(transaction["amount_minor"])
        kind = transaction.get("type")
        if kind in ("income", "refund"):
            balance += amount
        elif kind == "expense":
            balance -= amount
        elif kind == "transfer":
            description = transaction.get("description") or ""
            if description.startswith("Transfer to "):
                balance -= amount
            elif description.startswith("Transfer from "):
                balance += amount
    return balance


def calculate_account_balances(accounts: Iterable[Mapping[str, Any]], transactions: Iterable[Mapping[str, Any]]) -> dict[str, Decimal]:
    """Project balances for many accounts in one ledger pass.

    This avoids rescanning the complete transaction history once per account.
    The caller must supply only rows belonging to the authorized user.
    """
    balances = {
        account["id"]: minor_to_money(account.get("balance_minor", 0))
        for account in accounts
    }
    for transaction in transactions:
        account_id = transaction.get("account_id")
        if account_id not in balances:
            continue
        amount = minor_to_money(transaction["amount_minor"])
        kind = transaction.get("type")
        if kind in ("income", "refund"):
            balances[account_id] += amount
        elif kind == "expense":
            balances[account_id] -= amount
        elif kind == "transfer":
            description = transaction.get("description") or ""
            if description.startswith("Transfer to "):
                balances[account_id] -= amount
            elif description.startswith("Transfer from "):
                balances[account_id] += amount
    return balances


def serialize_account(account: Mapping[str, Any], transactions: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """Build the public account representation from persisted account data."""
    opening_balance = minor_to_money(account.get("balance_minor", 0))
    return {
        "id": account["id"],
        "name": account["name"],
        "account_type": "credit_card" if account["type"] == "card" else account["type"],
        "currency": account["currency"],
        "opening_balance": opening_balance,
        "balance": calculate_account_balance(account, transactions),
        "is_archived": account["is_archived"],
    }
