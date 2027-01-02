from datetime import datetime, timezone
from typing import Any
from uuid import uuid4
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from app.integrations.supabase import get_supabase_context

router = APIRouter(prefix="/drafts", tags=["transaction drafts"])

class DraftIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(default="Untitled draft", min_length=1, max_length=160)
    draft_type: str = Field(default="expense", pattern="^(expense|income|transfer)$")
    data: dict[str, Any]

class DraftPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str | None = Field(default=None, min_length=1, max_length=160)
    draft_type: str | None = Field(default=None, pattern="^(expense|income|transfer)$")
    data: dict[str, Any] | None = None

def _owned_query(user_id: str, draft_id: str | None = None):
    query = {"user_id": f"eq.{user_id}", "select": "*"}
    if draft_id is not None:
        query["id"] = f"eq.{draft_id}"
    return query

@router.post("/", status_code=201)
def create_draft(payload: DraftIn, ctx=Depends(get_supabase_context)):
    user, client = ctx
    now = datetime.now(timezone.utc).isoformat()
    row = {"id": str(uuid4()), "user_id": user.id, "title": payload.title,
           "draft_type": payload.draft_type, "data": payload.data,
           "created_at": now, "updated_at": now}
    rows = client.insert("transaction_drafts", row)
    if not rows:
        raise HTTPException(502, "Draft could not be saved")
    return rows[0]

@router.get("/")
def list_drafts(ctx=Depends(get_supabase_context)):
    user, client = ctx
    return client.select("transaction_drafts", _owned_query(user.id) | {"order": "updated_at.desc"})

@router.get("/{draft_id}")
def get_draft(draft_id: str, ctx=Depends(get_supabase_context)):
    user, client = ctx
    rows = client.select("transaction_drafts", _owned_query(user.id, draft_id) | {"limit": "1"})
    if not rows:
        raise HTTPException(404, "Draft not found")
    return rows[0]

@router.patch("/{draft_id}")
def update_draft(draft_id: str, payload: DraftPatch, ctx=Depends(get_supabase_context)):
    user, client = ctx
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(400, "No draft changes supplied")
    changes["updated_at"] = datetime.now(timezone.utc).isoformat()
    rows = client.update("transaction_drafts", _owned_query(user.id, draft_id), changes)
    if not rows:
        raise HTTPException(404, "Draft not found")
    return rows[0]

@router.delete("/{draft_id}", status_code=204)
def delete_draft(draft_id: str, ctx=Depends(get_supabase_context)):
    user, client = ctx
    rows = client.delete("transaction_drafts", _owned_query(user.id, draft_id))
    if not rows:
        raise HTTPException(404, "Draft not found")
    return None
