"""Pydantic schemas for categories"""

from datetime import datetime, timezone
from typing import Optional, List
from pydantic import BaseModel, ConfigDict, Field


class CategoryBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str = Field(max_length=100)
    type: str = Field(..., pattern="^(income|expense)$")
    subcategory: Optional[str] = Field(default=None, max_length=100)
    is_default: bool = False


class CategoryCreate(CategoryBase):
    pass


class CategoryUpdate(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: Optional[str] = Field(default=None, max_length=100)
    type: Optional[str] = Field(default=None, pattern="^(income|expense)$")
    subcategory: Optional[str] = Field(default=None, max_length=100)
    is_active: Optional[bool] = None


class Category(CategoryBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: Optional[str] = None
    is_active: bool = True
    created_at: datetime
    updated_at: datetime


class CategoryInDBBase(Category):
    pass


class CategoryResponse(Category):
    pass


class CategoryListResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    categories: List[CategoryResponse]
    total_count: int