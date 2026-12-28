"""Default starter categories for Phase 4"""

from datetime import datetime, timezone
from typing import List

DEFAULT_CATEGORIES = [
    # Income categories
    {"name": "Salary", "type": "income", "is_default": True, "order": 1},
    {"name": "Freelance", "type": "income", "is_default": True, "order": 2},
    {"name": "Investment", "type": "income", "is_default": True, "order": 3},
    {"name": "Gift", "type": "income", "is_default": True, "order": 4},
    {"name": "Other Income", "type": "income", "is_default": True, "order": 5},

    # Expense categories
    {"name": "Housing", "type": "expense", "is_default": True, "order": 1},
    {"name": "Transportation", "type": "expense", "is_default": True, "order": 2},
    {"name": "Food", "type": "expense", "is_default": True, "order": 3},
    {"name": "Utilities", "type": "expense", "is_default": True, "order": 4},
    {"name": "Healthcare", "type": "expense", "is_default": True, "order": 5},
    {"name": "Insurance", "type": "expense", "is_default": True, "order": 6},
    {"name": "Entertainment", "type": "expense", "is_default": True, "order": 7},
    {"name": "Personal Care", "type": "expense", "is_default": True, "order": 8},
    {"name": "Education", "type": "expense", "is_default": True, "order": 9},
    {"name": "Savings", "type": "expense", "is_default": True, "order": 10},
    {"name": "Debt", "type": "expense", "is_default": True, "order": 11},
    {"name": "Other Expenses", "type": "expense", "is_default": True, "order": 12},
]


def get_default_categories() -> List[dict]:
    """Return list of default categories"""
    return DEFAULT_CATEGORIES


def get_default_categories_by_type(category_type: str) -> List[dict]:
    """Return default categories filtered by type (income/expense)"""
    return [c for c in DEFAULT_CATEGORIES if c["type"] == category_type]