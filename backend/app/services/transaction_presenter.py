"""Pure response projection for persisted transaction ledger rows."""

from collections.abc import Mapping
from typing import Any

from app.integrations.supabase import minor_to_money


def serialize_transaction(
    row: Mapping[str, Any], pair: Mapping[str, Any] | None = None
) -> dict[str, Any]:
    """Convert a stored transaction row into the public API representation.

    Transfer source/destination IDs are reconstructed from the paired ledger
    row while preserving the existing persisted-description convention.
    """
    description = row.get("description") or ""
    is_out = row.get("type") == "transfer" and description.startswith("Transfer to ")
    is_in = row.get("type") == "transfer" and description.startswith("Transfer from ")
    return {
        "id": row["id"],
        "description": description,
        "amount": minor_to_money(row["amount_minor"]),
        "transaction_type": row["type"],
        "date": row["date"],
        "account_id": row["account_id"],
        "category_id": row.get("category_id"),
        "currency": row["currency"],
        "merchant": row.get("merchant"),
        "payment_method": row.get("payment_method"),
        "source_account_id": row["account_id"] if is_out else (pair["account_id"] if is_in and pair else None),
        "dest_account_id": pair["account_id"] if is_out and pair else (row["account_id"] if is_in else None),
        "original_transaction_id": row.get("refund_original_id"),
        "created_at": row.get("created_at"),
    }
