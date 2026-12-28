"""Single-use password reset flow; email delivery requires configured SMTP."""
import hashlib,secrets,smtplib
from datetime import datetime,timedelta,timezone
from email.message import EmailMessage
from uuid import uuid4
from fastapi import APIRouter,Depends,HTTPException
from pydantic import BaseModel,EmailStr,Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db import get_db,UserRecord,PasswordResetRecord
from app.auth.security import hash_password
from app.core.config import settings
router=APIRouter(prefix='/auth',tags=['authentication'])
class ResetRequest(BaseModel):email:EmailStr
class ResetConfirm(BaseModel):token:str=Field(min_length=20,max_length=256);new_password:str=Field(min_length=10,max_length=128)
def send_reset_email(email,token):
    if not all([settings.SMTP_HOST,settings.SMTP_USER,settings.SMTP_PASSWORD,settings.SMTP_FROM]):raise HTTPException(503,'Password reset email is not configured. Set SMTP_HOST, SMTP_USER, SMTP_PASSWORD and SMTP_FROM.')
    link=f"{settings.PASSWORD_RESET_REDIRECT_URL}?token={token}"
    message=EmailMessage();message['Subject']='Reset your SmartSpend AI password';message['From']=settings.SMTP_FROM;message['To']=email
    message.set_content(f"A password reset was requested for your SmartSpend AI account.\n\nUse this one-time link within 30 minutes:\n{link}\n\nIf you did not request this, ignore this email.")
    try:
        with smtplib.SMTP(settings.SMTP_HOST,settings.SMTP_PORT,timeout=15) as smtp:
            smtp.starttls();smtp.login(settings.SMTP_USER,settings.SMTP_PASSWORD);smtp.send_message(message)
    except (OSError,smtplib.SMTPException):raise HTTPException(502,'Unable to send password reset email right now')
@router.post('/password-reset-request')
def request_reset(data:ResetRequest,db:Session=Depends(get_db)):
    if settings.SUPABASE_URL: raise HTTPException(410, 'Use Supabase Auth password recovery')
    if not all([settings.SMTP_HOST,settings.SMTP_USER,settings.SMTP_PASSWORD,settings.SMTP_FROM]):
        raise HTTPException(503,'Password reset email is not configured')
    user=db.scalar(select(UserRecord).where(UserRecord.email==data.email.lower(),UserRecord.is_active.is_(True)))
    # Always return the same response to prevent account enumeration.
    if user:
        token=secrets.token_urlsafe(32);record=PasswordResetRecord(id=str(uuid4()),user_id=user.id,token_hash=hashlib.sha256(token.encode()).hexdigest(),expires_at=datetime.now(timezone.utc)+timedelta(minutes=30))
        db.add(record);db.commit()
        try:send_reset_email(user.email,token)
        except Exception:
            db.delete(record);db.commit()
            # Keep the response indistinguishable from the unknown-account path.
            return {'message':'If an account exists for this email, a password reset link has been sent.'}
    return {'message':'If an account exists for this email, a password reset link has been sent.'}
@router.post('/password-reset-confirm')
def confirm_reset(data:ResetConfirm,db:Session=Depends(get_db)):
    if settings.SUPABASE_URL: raise HTTPException(410, 'Use Supabase Auth password recovery')
    digest=hashlib.sha256(data.token.encode()).hexdigest();record=db.scalar(select(PasswordResetRecord).where(PasswordResetRecord.token_hash==digest,PasswordResetRecord.used_at.is_(None)))
    now=datetime.now(timezone.utc)
    if not record or record.expires_at.replace(tzinfo=timezone.utc)<=now:raise HTTPException(400,'Password reset link is invalid or expired')
    user=db.get(UserRecord,record.user_id)
    if not user or not user.is_active:raise HTTPException(400,'Password reset link is invalid or expired')
    user.password_hash=hash_password(data.new_password);user.token_version+=1;record.used_at=now;db.commit()
    return {'message':'Your password has been reset. Please sign in with your new password.'}
