"""Password hashing and signed local-development access/refresh tokens."""
import base64, hashlib, hmac, json, secrets, time
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.db import get_db, UserRecord
from app.core.config import settings
bearer=HTTPBearer(auto_error=False)
def hash_password(password:str)->str:
    salt=secrets.token_bytes(16);digest=hashlib.pbkdf2_hmac('sha256',password.encode(),salt,310_000)
    return base64.urlsafe_b64encode(salt+digest).decode()
def verify_password(password:str,stored:str)->bool:
    try:
        raw=base64.urlsafe_b64decode(stored.encode());check=hashlib.pbkdf2_hmac('sha256',password.encode(),raw[:16],310_000)
        return hmac.compare_digest(raw[16:],check)
    except Exception:return False
def _secret():
    value=settings.SECRET_KEY
    if settings.APP_ENV=='production' and (not value or value.startswith('LOCAL-ONLY') or len(value)<32):
        raise RuntimeError('A unique SECRET_KEY of at least 32 characters must be configured in production')
    return value
def _encode(payload):
    header=base64.urlsafe_b64encode(json.dumps({'alg':'HS256','typ':'JWT'},separators=(',',':')).encode()).decode().rstrip('=')
    body=base64.urlsafe_b64encode(json.dumps(payload,separators=(',',':')).encode()).decode().rstrip('=')
    message=f'{header}.{body}'.encode();sig=base64.urlsafe_b64encode(hmac.new(_secret().encode(),message,hashlib.sha256).digest()).decode().rstrip('=')
    return f'{header}.{body}.{sig}'
def issue_token(user:UserRecord,token_type='access',lifetime=3600):
    return _encode({'sub':user.id,'email':user.email,'iat':int(time.time()),'exp':int(time.time())+lifetime,'type':token_type,'ver':user.token_version})
def issue_pair(user:UserRecord):return {'access_token':issue_token(user,'access',3600),'refresh_token':issue_token(user,'refresh',30*24*3600),'token_type':'bearer','expires_in':3600}
def decode_token(token:str,expected_type='access'):
    try:
        header,payload,signature=token.split('.');expected=base64.urlsafe_b64encode(hmac.new(_secret().encode(),f'{header}.{payload}'.encode(),hashlib.sha256).digest()).decode().rstrip('=')
        if not hmac.compare_digest(signature,expected):raise ValueError()
        data=json.loads(base64.urlsafe_b64decode(payload+'='*(-len(payload)%4)))
        if int(data['exp'])<=int(time.time()) or data.get('type')!=expected_type:raise ValueError()
        return data
    except Exception:raise HTTPException(401,'Invalid or expired token',headers={'WWW-Authenticate':'Bearer'})
def current_user(credentials:HTTPAuthorizationCredentials|None=Depends(bearer),db:Session=Depends(get_db)):
    if not credentials:raise HTTPException(401,'Authentication required',headers={'WWW-Authenticate':'Bearer'})
    payload=decode_token(credentials.credentials,'access');user=db.get(UserRecord,payload.get('sub'))
    if not user or not user.is_active or payload.get('ver')!=user.token_version:raise HTTPException(401,'Session is no longer valid')
    return user
