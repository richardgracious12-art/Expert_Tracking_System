"""Transaction validation utilities for Phase 4"""

from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional, Tuple

from pydantic import ValidationError


class TransactionValidator:
    """Validates transaction data"""

    @staticmethod
    def validate_amount(amount: Decimal) -> bool:
        """Validate amount is positive and properly formatted"""
        if not isinstance(amount, Decimal):
            return False
        if amount <= 0:
            return False
        if amount.as_tuple().exponent < -2:
            return False
        return True

    @staticmethod
    def validate_date(date: datetime) -> bool:
        """Validate date is not in the future"""
        if date > datetime.now(timezone.utc):
            return False
        return True

    @staticmethod
    def validate_transaction_type(transaction_type: str) -> bool:
        """Validate transaction type is one of the allowed values"""
        allowed = {"income", "expense", "transfer", "refund"}
        return transaction_type in allowed

    @staticmethod
    def validate_positive_for_type(
        amount: Decimal, transaction_type: str
    ) -> Tuple[bool, Optional[str]]:
        """Validate amount is positive for income/expense/refund types"""
        if transaction_type in {"income", "expense", "refund"}:
            if amount <= 0:
                return False, f"Amount must be positive for {transaction_type} transactions"
        return True, None

    @staticmethod
    def validate_transfer_needs_accounts(
        amount: Decimal, source_account_id: Optional[str], dest_account_id: Optional[str]
    ) -> Tuple[bool, Optional[str]]:
        """Validate transfer has source and destination accounts"""
        if amount <= 0:
            return False, "Transfer amount must be positive"
        if not source_account_id or not dest_account_id:
            return False, "Transfer must have source and destination accounts"
        if source_account_id == dest_account_id:
            return False, "Source and destination accounts cannot be the same"
        return True, None

    @staticmethod
    def validate_refund_needs_original(
        refund_amount: Decimal, original_amount: Decimal
    ) -> Tuple[bool, Optional[str]]:
        """Validate refund doesn't exceed original amount"""
        if refund_amount > original_amount:
            return False, "Refund amount cannot exceed original transaction amount"
        return True, None

    @classmethod
    def validate_transaction(
        cls,
        amount: Decimal,
        transaction_type: str,
        date: datetime,
        account_id: Optional[str] = None,
        source_account_id: Optional[str] = None,
        dest_account_id: Optional[str] = None,
        original_amount: Optional[Decimal] = None,
    ) -> Tuple[bool, Optional[str]]:
        """Perform full validation of transaction fields"""
        if not cls.validate_amount(amount):
            return False, "Invalid amount"

        if not cls.validate_transaction_type(transaction_type):
            return False, f"Invalid transaction type: {transaction_type}"

        if not cls.validate_date(date):
            return False, "Date cannot be in the future"

        if not cls.validate_positive_for_type(amount, transaction_type)[0]:
            return False, "Invalid amount for transaction type"

        if transaction_type == "transfer":
            valid, error = cls.validate_transfer_needs_accounts(
                amount, source_account_id, dest_account_id
            )
            if not valid:
                return False, error

        if transaction_type == "refund" and original_amount is not None:
            valid, error = cls.validate_refund_needs_original(amount, original_amount)
            if not valid:
                return False, error

        return True, None