"""Supabase-managed Google OAuth initiation."""
from urllib.parse import urlencode
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, HttpUrl
from app.core.config import settings
router=APIRouter(prefix="/auth",tags=["authentication"])
class OAuthStart(BaseModel):redirect_to:HttpUrl
@router.post("/google-oauth/init")
def google_oauth_init(data:OAuthStart):
    if not settings.SUPABASE_URL or not settings.SUPABASE_ANON_KEY:
        raise HTTPException(503,"Google OAuth requires Supabase URL and anon key configuration")
    query=urlencode({"provider":"google","redirect_to":str(data.redirect_to)})
    return {"auth_url":f"{settings.SUPABASE_URL.rstrip('/')}/auth/v1/authorize?{query}"}
