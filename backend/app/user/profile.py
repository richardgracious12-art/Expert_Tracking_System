from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from app.integrations.supabase import get_supabase_context
from app.core.config import settings

router = APIRouter(prefix="/user", tags=["profile"])

class ProfilePatch(BaseModel):
    full_name: str | None = Field(default=None, max_length=200)
    avatar_url: str | None = Field(default=None, max_length=2048)
    preferred_currency: str | None = Field(default=None, pattern="^[A-Z]{3}$")
    locale: str | None = Field(default=None, max_length=32)
    month_start_day: int | None = Field(default=None, ge=1, le=28)

def _profile_response(row: dict, user) -> dict:
    return {
        "user_id": row["id"], "email": user.email,
        "full_name": row.get("full_name"), "avatar_url": row.get("avatar_url"),
        "preferred_currency": row.get("preferred_currency"),
        "locale": row.get("locale"), "month_start_day": row.get("month_start_day"),
        "created_at": row.get("created_at"), "updated_at": row.get("updated_at"),
    }

@router.get("/profile")
def get_profile(ctx=Depends(get_supabase_context)):
    user, client = ctx
    rows = client.select("profiles", {"select": "*", "id": f"eq.{user.id}", "limit": "1"})
    if not rows: raise HTTPException(404, "Profile not found")
    return _profile_response(rows[0], user)

@router.patch("/profile")
def update_profile(data: ProfilePatch, ctx=Depends(get_supabase_context)):
    user, client = ctx
    changes = data.model_dump(exclude_unset=True)
    if not changes: raise HTTPException(400, "No profile fields supplied")
    avatar_url = changes.get("avatar_url")
    if avatar_url is not None:
        expected_prefix = settings.SUPABASE_URL.rstrip("/") + f"/storage/v1/object/public/avatars/{user.id}/"
        if not avatar_url.startswith(expected_prefix):
            raise HTTPException(422, "Profile photos must use this account's SmartSpend avatar storage.")
    rows = client.update("profiles", {"id": f"eq.{user.id}"}, changes)
    if not rows: raise HTTPException(404, "Profile not found")
    return _profile_response(rows[0], user)
