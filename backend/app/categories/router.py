import threading
import time

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field
from app.core.config import settings
from app.integrations.supabase import SupabaseREST, get_supabase_context

# Only global, system-owned category metadata is shared-cached. User categories
# and every authenticated response remain private and are never put in this cache.
_PUBLIC_CACHE_TTL_SECONDS = 300
_public_category_cache: dict[str, tuple[float, list[dict]]] = {}
_public_category_cache_lock = threading.Lock()


def invalidate_public_category_cache() -> None:
    with _public_category_cache_lock:
        _public_category_cache.clear()

router = APIRouter(prefix="/categories", tags=["categories"])
class CategoryIn(BaseModel):
    name: str = Field(min_length=1, max_length=50)
    type: str = Field(pattern="^(income|expense|both)$")
    parent_id: str | None = None
    icon: str | None = None
    color: str | None = Field(default=None, pattern="^#[0-9A-Fa-f]{6}$")
class CategoryPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=50)
    type: str | None = Field(default=None, pattern="^(income|expense|both)$")
    parent_id: str | None = None
    icon: str | None = None
    color: str | None = Field(default=None, pattern="^#[0-9A-Fa-f]{6}$")

def _out(c):
    return {"id": c["id"], "name": c["name"], "type": c["type"], "parent_id": c.get("parent_id"), "is_system": c["is_system"], "is_active": True, "icon": c.get("icon"), "color": c.get("color")}


@router.get("/public")
def list_public_categories(category_type: str | None = None, response: Response = None):
    """Public read-only catalog of global system categories, shared for five minutes."""
    if not settings.SUPABASE_URL or not settings.SUPABASE_ANON_KEY:
        raise HTTPException(503, "Public category catalog is unavailable")
    cache_key = category_type or "*"
    now = time.monotonic()
    with _public_category_cache_lock:
        cached = _public_category_cache.get(cache_key)
        if cached and now - cached[0] < _PUBLIC_CACHE_TTL_SECONDS:
            rows = cached[1]
            cache_status = "HIT"
        else:
            rows = None
            cache_status = "MISS"
    if rows is None:
        public_client = SupabaseREST(settings.SUPABASE_ANON_KEY)
        rows = public_client.select("categories", {
            "select": "id,name,type,parent_id,is_system,icon,color",
            "user_id": "is.null",
            "is_system": "eq.true",
            "order": "name.asc",
        })
        if category_type:
            rows = [row for row in rows if row["type"] in (category_type, "both")]
        with _public_category_cache_lock:
            _public_category_cache[cache_key] = (time.monotonic(), rows)
    response.headers["Cache-Control"] = "public, max-age=0, must-revalidate"
    response.headers["X-SmartSpend-Cache"] = cache_status
    response.headers["X-SmartSpend-Cache-TTL"] = str(_PUBLIC_CACHE_TTL_SECONDS)
    return {"categories": [_out(row) for row in rows], "total_count": len(rows)}


@router.get("/")
def list_categories(category_type: str | None = None, page: int = Query(1, ge=1), per_page: int = Query(100, ge=1, le=100), response: Response = None, ctx=Depends(get_supabase_context)):
    if response is not None:
        response.headers["Cache-Control"] = "private, no-store"
    user, client = ctx
    rows = client.select("categories", {"select": "*", "or": f"(user_id.eq.{user.id},user_id.is.null)", "order": "is_system.desc,name.asc"})
    if category_type: rows = [r for r in rows if r["type"] in (category_type, "both")]
    start = (page - 1) * per_page
    return {"categories": [_out(r) for r in rows[start:start + per_page]], "total_count": len(rows), "page": page, "per_page": per_page}

@router.post("/", status_code=201)
def create_category(data: CategoryIn, ctx=Depends(get_supabase_context)):
    user, client = ctx
    if data.parent_id:
        parents = client.select("categories", {"select": "id,type", "id": f"eq.{data.parent_id}", "or": f"(user_id.eq.{user.id},user_id.is.null)", "limit": "1"})
        if not parents or parents[0]["type"] not in (data.type, "both"): raise HTTPException(400, "Invalid parent category")
    values = data.model_dump()
    values.update({"user_id": user.id, "is_system": False})
    rows = client.insert("categories", values)
    if not rows: raise HTTPException(502, "Category creation returned no record")
    invalidate_public_category_cache()
    return _out(rows[0])

@router.patch("/{category_id}")
def update_category(category_id: str, data: CategoryPatch, ctx=Depends(get_supabase_context)):
    user, client = ctx
    changes = data.model_dump(exclude_unset=True)
    if not changes: raise HTTPException(400, "No category fields supplied")
    rows = client.update("categories", {"id": f"eq.{category_id}", "user_id": f"eq.{user.id}", "is_system": "eq.false"}, changes)
    if not rows: raise HTTPException(404, "Custom category not found")
    invalidate_public_category_cache()
    return _out(rows[0])

@router.delete("/{category_id}", status_code=204)
def archive_category(category_id: str, ctx=Depends(get_supabase_context)):
    user, client = ctx
    # Categories have no archive column in the deployed schema; deleting a custom category is safe only if unreferenced.
    rows = client.delete("categories", {"id": f"eq.{category_id}", "user_id": f"eq.{user.id}", "is_system": "eq.false"})
    if not rows: return None
    invalidate_public_category_cache()
