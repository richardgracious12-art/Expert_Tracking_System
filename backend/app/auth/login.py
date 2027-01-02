from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.db import get_db, UserRecord
from app.auth.security import verify_password, issue_pair, decode_token, current_user, hash_password
from app.core.config import settings
from app.integrations.supabase import get_supabase_context
import httpx, secrets
router=APIRouter(prefix='/auth',tags=['authentication'])
class LoginRequest(BaseModel):email:EmailStr;password:str=Field(min_length=1,max_length=128)
class AuthResponse(BaseModel):access_token:str;refresh_token:str;token_type:str='bearer';expires_in:int=3600;user:dict
class RefreshRequest(BaseModel):refresh_token:str
@router.post('/login',response_model=AuthResponse)
def login(data:LoginRequest,db:Session=Depends(get_db)):
    if settings.SUPABASE_URL:
        raise HTTPException(410,'Use Supabase Auth to sign in')
    user=db.scalar(select(UserRecord).where(UserRecord.email==data.email.lower()))
    if not user or not verify_password(data.password,user.password_hash) or not user.is_active:raise HTTPException(401,'Invalid email or password')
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

