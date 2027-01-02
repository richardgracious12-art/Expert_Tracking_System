from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.db import get_db, UserRecord
from app.auth.security import verify_password, issue_pair, decode_token, current_user, hash_password
from app.core.config import settings
from app.integrations.supabase import get_supabase_context, _validate_public_api_key
from app.auth.throttle import login_throttle, get_login_throttle
import httpx, secrets
router=APIRouter(prefix='/auth',tags=['authentication'])
class LoginRequest(BaseModel):email:EmailStr;password:str=Field(min_length=1,max_length=128)
class AuthResponse(BaseModel):access_token:str;refresh_token:str;token_type:str='bearer';expires_in:int=3600;user:dict
class RefreshRequest(BaseModel):refresh_token:str
@router.post('/login',response_model=AuthResponse)
def login(data:LoginRequest,db:Session=Depends(get_db),request:Request=None):
    if settings.SUPABASE_URL:
        raise HTTPException(410,'Use Supabase Auth to sign in')
    account=data.email.strip().lower()
    network=request.client.host if request and request.client else 'unknown'
    retry_after=login_throttle.check(account,network)
    if retry_after:
        raise HTTPException(429,'Too many failed login attempts. Please wait before trying again.',headers={'Retry-After':str(retry_after)})
    user=db.scalar(select(UserRecord).where(UserRecord.email==account))
    if not user or not verify_password(data.password,user.password_hash) or not user.is_active:
        login_throttle.failure(account,network)
        raise HTTPException(401,'Invalid email or password')
    login_throttle.success(account,network)
    return AuthResponse(**issue_pair(user),user={'id':user.id,'email':user.email,'full_name':user.full_name})
@router.post('/refresh',response_model=AuthResponse)
def refresh(data:RefreshRequest,db:Session=Depends(get_db)):
    payload=decode_token(data.refresh_token,'refresh');user=db.get(UserRecord,payload.get('sub'))
    if not user or not user.is_active or payload.get('ver')!=user.token_version:raise HTTPException(401,'Refresh session is no longer valid')
    user.token_version+=1
    db.commit();db.refresh(user)
    return AuthResponse(**issue_pair(user),user={'id':user.id,'email':user.email,'full_name':user.full_name})
@router.post('/logout')
def logout(ctx=Depends(get_supabase_context)):
    user, _client = ctx
    # Supabase client-side signOut performs session revocation; this endpoint only confirms the authenticated identity.
    return {'message':'Authenticated session identified. Complete sign-out with Supabase Auth in the client.'}
@router.get('/me')
def me(ctx=Depends(get_supabase_context)):
    user, client = ctx
    rows = client.select('profiles', {'select':'full_name,avatar_url', 'id':f'eq.{user.id}', 'limit':'1'})
    row = rows[0] if rows else {}
    return {'id':user.id,'email':user.email,'full_name':row.get('full_name'),'avatar_url':row.get('avatar_url')}


class SupabaseLoginResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int = 3600


@router.post("/supabase/login", response_model=SupabaseLoginResponse)
def supabase_password_login(data: LoginRequest, request: Request):
    """Proxy password sign-in through the API so account and IP limits share Redis."""
    if not settings.SUPABASE_URL or not settings.SUPABASE_ANON_KEY:
        raise HTTPException(503, "Supabase Auth is not configured on the API")
    _validate_public_api_key()

    account = data.email.strip().lower()
    network = request.client.host if request.client else "unknown"
    throttle = get_login_throttle(
        settings.REDIS_URL,
        settings.SECRET_KEY,
        account_limit=settings.LOGIN_ACCOUNT_LIMIT,
        network_limit=settings.LOGIN_NETWORK_LIMIT,
        window_seconds=settings.LOGIN_WINDOW_SECONDS,
        base_cooldown_seconds=settings.LOGIN_BASE_COOLDOWN_SECONDS,
        max_cooldown_seconds=settings.LOGIN_MAX_COOLDOWN_SECONDS,
    )
    try:
        retry_after = throttle.check(account, network)
    except Exception as exc:
        raise HTTPException(503, "Login protection is temporarily unavailable.",
                            headers={"Retry-After": "5"}) from exc
    if retry_after:
        raise HTTPException(
            429,
            "Too many failed login attempts. Please wait before trying again.",
            headers={"Retry-After": str(retry_after)},
        )

    try:
        response = httpx.post(
            settings.SUPABASE_URL.rstrip("/") + "/auth/v1/token",
            params={"grant_type": "password"},
            headers={
                "apikey": settings.SUPABASE_ANON_KEY,
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            json={"email": account, "password": data.password},
            timeout=12,
        )
    except httpx.HTTPError as exc:
        raise HTTPException(502, "Supabase Auth is temporarily unavailable.") from exc

    try:
        payload = response.json()
    except ValueError:
        payload = {}

    if response.status_code >= 400:
        error_code = str(payload.get("code") or payload.get("error_code") or "")
        if response.status_code == 400 and error_code == "invalid_credentials":
            try:
                throttle.failure(account, network)
            except Exception as exc:
                raise HTTPException(503, "Login protection is temporarily unavailable.",
                                    headers={"Retry-After": "5"}) from exc
            raise HTTPException(401, "Invalid email or password")
        if response.status_code == 429:
            retry = response.headers.get("Retry-After", "30")
            raise HTTPException(429, "Supabase Auth rate limit reached. Please try again later.",
                                headers={"Retry-After": retry})
        if response.status_code in (400, 401, 403):
            detail = payload.get("msg") or payload.get("message") or "Unable to sign in with these credentials."
            raise HTTPException(response.status_code, str(detail)[:200])
        raise HTTPException(502, "Supabase Auth could not complete the sign-in request.")

    if not payload.get("access_token") or not payload.get("refresh_token"):
        raise HTTPException(502, "Supabase Auth returned an incomplete session.")

    try:
        throttle.success(account, network)
    except Exception as exc:
        # Do not hand out a new session if shared protection cannot update state.
        raise HTTPException(503, "Login protection is temporarily unavailable.",
                            headers={"Retry-After": "5"}) from exc

    return SupabaseLoginResponse(
        access_token=payload["access_token"],
        refresh_token=payload["refresh_token"],
        token_type=payload.get("token_type", "bearer"),
        expires_in=int(payload.get("expires_in", 3600)),
    )
