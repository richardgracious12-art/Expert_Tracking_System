from fastapi import Depends
from app.auth.security import current_user, decode_token
from app.auth.schemas import TokenPayload, User
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
security=HTTPBearer()
async def verify_token(credentials:HTTPAuthorizationCredentials=Depends(security)):
    data=decode_token(credentials.credentials)
    return TokenPayload(sub=data["sub"],email=data["email"],role="user",iat=data["iat"],exp=data["exp"])
async def get_current_user(user=Depends(current_user)):
    return User(id=user.id,email=user.email,role="user",full_name=user.full_name,is_active=user.is_active)
async def get_current_active_user(user=Depends(get_current_user)):
    return user
async def verify_supabase_token(token:str)->bool:
    import httpx
    from app.core.config import settings
    if not settings.SUPABASE_URL or not settings.SUPABASE_ANON_KEY:return False
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            r=await client.get(f"{settings.SUPABASE_URL.rstrip('/')}/auth/v1/user",headers={"apikey":settings.SUPABASE_ANON_KEY,"Authorization":f"Bearer {token}"})
        return r.status_code==200
    except httpx.HTTPError:return False
