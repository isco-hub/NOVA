from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.core.security import (
    hash_password, verify_password, create_access_token, create_refresh_token,
    decode_token, generate_mfa_secret, generate_mfa_qr_base64,
    verify_mfa_token,
)
from app.core.deps import get_current_user, get_optional_user
from app.models.user import User, LoginHistory, Role
from app.models.session import UserSession
from app.schemas.auth import (
    RegisterRequest, LoginRequest, LoginResponse, TokenResponse,
    ForgotPasswordRequest, ResetPasswordRequest, VerifyEmailRequest,
    MFASetupResponse, MFAVerifyRequest, MFADisableRequest,
    SessionResponse, LoginHistoryResponse,
)

router = APIRouter()


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(data: RegisterRequest, db: Annotated[AsyncSession, Depends(get_db)]):
    existing = await db.execute(select(User).where(User.email == data.email))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")
    user = User(
        email=data.email,
        password_hash=hash_password(data.password),
        first_name=data.first_name,
        last_name=data.last_name,
        phone=data.phone,
    )
    db.add(user)
    await db.flush()
    access_token = create_access_token(str(user.id), {"email": user.email})
    refresh_token = create_refresh_token(str(user.id))
    db.add(UserSession(user_id=user.id, token=access_token, refresh_token=refresh_token))
    return {
        "success": True,
        "message": "Registration successful. Please verify your email.",
        "tokens": TokenResponse(access_token=access_token, refresh_token=refresh_token, expires_in=1800),
    }


@router.post("/login")
async def login(data: LoginRequest, request: Request, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(User).where(User.email == data.email))
    user = result.scalar_one_or_none()
    if not user or not user.password_hash or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is inactive")
    if user.mfa_enabled:
        return {"mfa_required": True, "user_id": str(user.id)}
    access_token = create_access_token(str(user.id), {"email": user.email})
    refresh_token = create_refresh_token(str(user.id))
    db.add(UserSession(
        user_id=user.id, token=access_token, refresh_token=refresh_token,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    ))
    db.add(LoginHistory(
        user_id=user.id, is_successful=True,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    ))
    user.last_login_at = __import__("datetime").datetime.now(__import__("datetime").timezone.utc)
    return {
        "success": True,
        "tokens": TokenResponse(access_token=access_token, refresh_token=refresh_token, expires_in=1800),
    }


@router.post("/logout")
async def logout(user: Annotated[User, Depends(get_current_user)], db: Annotated[AsyncSession, Depends(get_db)]):
    sessions = await db.execute(
        select(UserSession).where(UserSession.user_id == user.id, UserSession.is_active == True)
    )
    for session in sessions.scalars():
        session.is_active = False
    return {"success": True, "message": "Logged out successfully"}


@router.post("/refresh")
async def refresh_token(token_data: dict, db: Annotated[AsyncSession, Depends(get_db)]):
    refresh_token = token_data.get("refresh_token")
    if not refresh_token:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Refresh token required")
    payload = decode_token(refresh_token)
    if not payload or payload.get("type") != "refresh":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")
    user_id = payload.get("sub")
    result = await db.execute(select(User).where(User.id == user_id, User.is_active == True))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    access_token = create_access_token(str(user.id), {"email": user.email})
    new_refresh = create_refresh_token(str(user.id))
    return {
        "access_token": access_token,
        "refresh_token": new_refresh,
        "token_type": "bearer",
        "expires_in": 1800,
    }


@router.post("/verify-email")
async def verify_email(data: VerifyEmailRequest, db: Annotated[AsyncSession, Depends(get_db)]):
    payload = decode_token(data.token)
    if not payload:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid token")
    user_id = payload.get("sub")
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    user.is_verified = True
    return {"success": True, "message": "Email verified successfully"}


@router.post("/forgot-password")
async def forgot_password(data: ForgotPasswordRequest, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(User).where(User.email == data.email))
    user = result.scalar_one_or_none()
    if user:
        token = create_access_token(str(user.id), {"purpose": "password_reset"})
    return {"success": True, "message": "If the email exists, a reset link has been sent"}


@router.post("/reset-password")
async def reset_password(data: ResetPasswordRequest, db: Annotated[AsyncSession, Depends(get_db)]):
    payload = decode_token(data.token)
    if not payload or payload.get("purpose") != "password_reset":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired token")
    user_id = payload.get("sub")
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    user.password_hash = hash_password(data.password)
    return {"success": True, "message": "Password reset successfully"}


@router.post("/mfa/setup")
async def setup_mfa(user: Annotated[User, Depends(get_current_user)]):
    secret = generate_mfa_secret()
    qr_code = generate_mfa_qr_base64(secret, user.email)
    return MFASetupResponse(secret=secret, qr_code=qr_code)


@router.post("/mfa/verify")
async def verify_mfa(
    data: MFAVerifyRequest,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    if not user.mfa_secret:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="MFA not set up")
    if not verify_mfa_token(user.mfa_secret, data.token):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid token")
    user.mfa_enabled = True
    return {"success": True, "message": "MFA enabled successfully"}


@router.post("/mfa/disable")
async def disable_mfa(
    data: MFADisableRequest,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    if not user.mfa_enabled:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="MFA not enabled")
    if not verify_mfa_token(user.mfa_secret, data.token):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid token")
    user.mfa_enabled = False
    user.mfa_secret = None
    return {"success": True, "message": "MFA disabled successfully"}


@router.get("/sessions")
async def list_sessions(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(
        select(UserSession).where(UserSession.user_id == user.id).order_by(UserSession.created_at.desc())
    )
    sessions = result.scalars().all()
    return [SessionResponse(
        id=str(s.id), device=s.device, ip_address=s.ip_address,
        location=s.location, is_active=s.is_active,
        created_at=s.created_at, expires_at=s.expires_at,
    ) for s in sessions]


@router.delete("/sessions/{session_id}")
async def revoke_session(
    session_id: str,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(
        select(UserSession).where(UserSession.id == session_id, UserSession.user_id == user.id)
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")
    session.is_active = False
    return {"success": True, "message": "Session revoked"}


@router.get("/login-history")
async def get_login_history(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(
        select(LoginHistory).where(LoginHistory.user_id == user.id).order_by(LoginHistory.created_at.desc()).limit(50)
    )
    history = result.scalars().all()
    return [LoginHistoryResponse(
        id=str(h.id), ip_address=h.ip_address, device=h.device,
        location=h.location, is_successful=h.is_successful,
        failure_reason=h.failure_reason, created_at=h.created_at,
    ) for h in history]
