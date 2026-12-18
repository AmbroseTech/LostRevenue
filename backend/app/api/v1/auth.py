from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_default_workspace
from app.billing.service import get_or_create_subscription
from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.models.models import AuditLog, ReferralCode, RefreshToken, User, Workspace, WorkspaceMember

router = APIRouter(prefix="/auth", tags=["Authentication"])


class RegisterRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=150)
    password: str = Field(min_length=8, max_length=128)
    company_name: Optional[str] = Field(default=None, max_length=150)
    referral_code: Optional[str] = Field(default=None, max_length=32)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class RefreshRequest(BaseModel):
    refresh_token: str


def _serialize_user(user: User, workspace: Workspace, plan_code: str) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "company_name": user.company_name,
        "role": user.role,
        "plan_code": plan_code,
        "default_workspace_id": workspace.id,
        "default_workspace_name": workspace.name,
        "created_at": user.created_at.isoformat(),
    }


def _issue_tokens(db: Session, user: User) -> tuple[str, str]:
    settings = get_settings()
    access = create_access_token(user.id, user.role)
    refresh, jti = create_refresh_token(user.id, user.role)
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=hash_token(refresh),
            jti=jti,
            expires_at=datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        )
    )
    db.commit()
    return access, refresh


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    existing = db.query(User).filter(User.email == email).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists.")

    user = User(
        email=email,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        company_name=payload.company_name.strip() if payload.company_name else None,
        role="free",
    )
    db.add(user)
    db.flush()

    ws = Workspace(
        name=payload.company_name.strip() if payload.company_name else f"{user.full_name}'s Workspace",
        slug=f"ws-{user.id[:8]}-{secrets.token_hex(2)}",
        owner_id=user.id,
        workspace_type="personal",
    )
    db.add(ws)
    db.flush()
    db.add(WorkspaceMember(workspace_id=ws.id, user_id=user.id, role="owner"))

    # Create referral code for new user
    db.add(ReferralCode(user_id=user.id, code=f"LR-{secrets.token_hex(4).upper()}"))

    if payload.referral_code:
        ref = db.query(ReferralCode).filter(ReferralCode.code == payload.referral_code.strip().upper()).first()
        if ref and ref.user_id != user.id:
            ref.signups_count += 1

    db.add(AuditLog(actor_id=user.id, action="user.registered", resource_type="user", resource_id=user.id))
    db.commit()
    db.refresh(user)

    sub = get_or_create_subscription(db, user)
    access, refresh = _issue_tokens(db, user)
    return {
        "access_token": access,
        "refresh_token": refresh,
        "token_type": "bearer",
        "user": _serialize_user(user, ws, sub.plan_code),
    }


@router.post("/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    user = db.query(User).filter(User.email == email, User.deleted_at.is_(None)).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is disabled.")

    ws = get_default_workspace(db, user)
    sub = get_or_create_subscription(db, user)
    access, refresh = _issue_tokens(db, user)
    return {
        "access_token": access,
        "refresh_token": refresh,
        "token_type": "bearer",
        "user": _serialize_user(user, ws, sub.plan_code),
    }


@router.post("/refresh")
def refresh_tokens(payload: RefreshRequest, db: Session = Depends(get_db)):
    try:
        decoded = decode_token(payload.refresh_token)
    except Exception:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired refresh token.")

    if decoded.get("type") != "refresh":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type.")

    token_row = db.query(RefreshToken).filter(RefreshToken.token_hash == hash_token(payload.refresh_token)).first()
    if not token_row or token_row.revoked:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token has been revoked.")

    token_row.revoked = True
    user = db.query(User).filter(User.id == token_row.user_id, User.deleted_at.is_(None)).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found.")

    access, new_refresh = _issue_tokens(db, user)
    return {"access_token": access, "refresh_token": new_refresh, "token_type": "bearer"}


@router.post("/logout")
def logout(payload: Optional[RefreshRequest] = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if payload and payload.refresh_token:
        row = db.query(RefreshToken).filter(RefreshToken.token_hash == hash_token(payload.refresh_token)).first()
        if row and row.user_id == user.id:
            row.revoked = True
            db.commit()
    return {"message": "Logged out successfully."}


@router.get("/me")
def me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ws = get_default_workspace(db, user)
    sub = get_or_create_subscription(db, user)
    return _serialize_user(user, ws, sub.plan_code)


@router.delete("/account")
def delete_account(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    user.is_active = False
    user.deleted_at = datetime.now(timezone.utc)
    db.add(AuditLog(actor_id=user.id, action="user.deleted", resource_type="user", resource_id=user.id))
    db.commit()
    return {"message": "Account scheduled for deletion and deactivated."}
