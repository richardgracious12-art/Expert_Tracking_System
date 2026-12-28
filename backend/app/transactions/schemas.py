"""Pydantic schemas for transactions"""

from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional, Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.utils.money import to_decimal


class TransactionBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    description: str = Field(max_length=500)
    amount: Decimal = Field(decimal_places=2, max_digits=12)
    transaction_type: Literal["income", "expense", "transfer", "refund"]
    date: datetime
    category_id: Optional[str] = None
    account_id: str
    payment_method: Optional[str] = Field(default=None, max_length=100)
    merchant: Optional[str] = Field(default=None, max_length=200)
    is_split: bool = False
    parent_transaction_id: Optional[str] = None


class TransactionCreate(TransactionBase):
    @field_validator("amount")
    @classmethod
    def validate_positive_amount(cls, v):
        if v <= 0:
            raise ValueError("Amount must be positive")
        return v

    @field_validator("date")
    @classmethod
    def validate_date(cls, v):
        if v > datetime.now(timezone.utc):
            raise ValueError("Date cannot be in the future")
        return v


class TransactionUpdate(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    description: Optional[str] = Field(default=None, max_length=500)
    amount: Optional[Decimal] = Field(default=None, decimal_places=2, max_digits=12)
    transaction_type: Optional[Literal["income", "expense", "transfer", "refund"]] = None
    date: Optional[datetime] = None
    category_id: Optional[str] = None
    account_id: Optional[str] = None
    payment_method: Optional[str] = Field(default=None, max_length=100)
    merchant: Optional[str] = Field(default=None, max_length=200)
    is_active: Optional[bool] = None

    @field_validator("amount", mode="before")
    @classmethod
    def validate_positive_amount(cls, v):
        if v is not None and v <= 0:
            raise ValueError("Amount must be positive")
        return v


class TransactionResponse(TransactionBase):
    id: str
    user_id: str
    is_active: bool = True
    created_at: datetime
    updated_at: datetime
    pending: bool = False


class TransactionListResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    transactions: list[TransactionResponse]
    total_count: int
    page: int
    per_page: int