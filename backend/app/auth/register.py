from uuid import uuid4
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.db import get_db, UserRecord
from app.auth.security import hash_password, issue_pair
from app.core.config import settings
router=APIRouter(prefix='/auth',tags=['authentication'])
class RegisterRequest(BaseModel):email:EmailStr;password:str=Field(min_length=10,max_length=128);full_name:str|None=Field(default=None,max_length=200)
class AuthResponse(BaseModel):access_token:str;refresh_token:str;token_type:str='bearer';expires_in:int=3600;user:dict
@router.post('/register',status_code=201,response_model=AuthResponse)
def register(data:RegisterRequest,db:Session=Depends(get_db)):
    if settings.SUPABASE_URL:
        raise HTTPException(410,'Use Supabase Auth to create accounts')
    email=data.email.lower()
    if db.scalar(select(UserRecord).where(UserRecord.email==email)):raise HTTPException(409,'An account with this email already exists')
    user=UserRecord(id=str(uuid4()),email=email,password_hash=hash_password(data.password),full_name=data.full_name)
    db.add(user);db.commit();db.refresh(user);tokens=issue_pair(user)
    return AuthResponse(**tokens,user={'id':user.id,'email':user.email,'full_name':user.full_name})
