from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from app.integrations.supabase import get_supabase_context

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

@router.get("/")
def list_categories(category_type: str | None = None, page: int = Query(1, ge=1), per_page: int = Query(100, ge=1, le=100), ctx=Depends(get_supabase_context)):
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
    return _out(rows[0])

@router.patch("/{category_id}")
def update_category(category_id: str, data: CategoryPatch, ctx=Depends(get_supabase_context)):
    user, client = ctx
    changes = data.model_dump(exclude_unset=True)
    if not changes: raise HTTPException(400, "No category fields supplied")
    rows = client.update("categories", {"id": f"eq.{category_id}", "user_id": f"eq.{user.id}", "is_system": "eq.false"}, changes)
    if not rows: raise HTTPException(404, "Custom category not found")
    return _out(rows[0])

@router.delete("/{category_id}", status_code=204)
def archive_category(category_id: str, ctx=Depends(get_supabase_context)):
    user, client = ctx
    # Categories have no archive column in the deployed schema; deleting a custom category is safe only if unreferenced.
    rows = client.delete("categories", {"id": f"eq.{category_id}", "user_id": f"eq.{user.id}", "is_system": "eq.false"})
    if not rows: return None
