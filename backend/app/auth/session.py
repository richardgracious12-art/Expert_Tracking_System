from fastapi import APIRouter, Depends
from app.integrations.supabase import get_supabase_context
router = APIRouter(prefix="/auth", tags=["authentication"])
@router.get("/session")
def session(ctx=Depends(get_supabase_context)):
    user, client = ctx
    rows = client.select("profiles", {"select": "full_name", "id": f"eq.{user.id}", "limit": "1"})
    return {"authenticated": True, "user": {"id": user.id, "email": user.email, "full_name": rows[0].get("full_name") if rows else None}}
