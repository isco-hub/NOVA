from datetime import datetime, timezone, timedelta
from typing import Optional, Tuple, List
import logging

from sqlalchemy import select, or_, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    get_password_hash, verify_password, create_access_token, create_refresh_token,
    verify_token, generate_verification_token, generate_password_reset_token,
    generate_mfa_secret, get_mfa_uri, generate_mfa_qrcode, verify_mfa_code,
)
from app.core.config import settings
from app.models.user import User, UserSession, LoginHistory, Role
from app.schemas.auth import RegisterRequest, LoginRequest
from app.utils.helpers import parse_user_agent

logger = logging.getLogger(__name__)


class AuthService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def register(self, data: RegisterRequest, ip_address: Optional[str] = None,
                       user_agent: Optional[str] = None) -> User:
        existing = await self.db.execute(
            select(User).where(User.email == data.email)
        )
        if existing.scalar_one_or_none():
            raise ValueError("Email already registered")

        role_result = await self.db.execute(
            select(Role).where(Role.slug == "customer")
        )
        role = role_result.scalar_one_or_none()

        user = User(
            email=data.email,
            password_hash=get_password_hash(data.password),
            first_name=data.first_name,
            last_name=data.last_name,
            phone=data.phone,
            role_id=role.id if role else None,
            is_verified=False,
        )
        self.db.add(user)
        await self.db.flush()

        verification_token = generate_verification_token()

        from app.core.cache import redis_cache
        await redis_cache.set(
            f"verify:{verification_token}",
            {"user_id": user.id, "email": user.email},
            expire=86400,
        )

        logger.info(f"User registered: {user.email} (ID: {user.id})")
        return user

    async def login(self, data: LoginRequest, ip_address: Optional[str] = None,
                    user_agent: Optional[str] = None) -> Tuple[User, str, str]:
        result = await self.db.execute(
            select(User).where(User.email == data.email)
        )
        user = result.scalar_one_or_none()

        if not user or not verify_password(data.password, user.password_hash):
            await self._record_login_attempt(None, ip_address, user_agent, False, "Invalid credentials")
            raise ValueError("Invalid email or password")

        if not user.is_active:
            await self._record_login_attempt(user.id, ip_address, user_agent, False, "Account inactive")
            raise ValueError("Account is inactive")

        if user.mfa_enabled:
            if not data.mfa_code:
                await self._record_login_attempt(user.id, ip_address, user_agent, False, "MFA code required")
                raise ValueError("MFA code required")
            if not verify_mfa_code(user.mfa_secret, data.mfa_code):
                await self._record_login_attempt(user.id, ip_address, user_agent, False, "Invalid MFA code")
                raise ValueError("Invalid MFA code")

        access_token = create_access_token({"sub": str(user.id)})
        refresh_token = create_refresh_token({"sub": str(user.id)})

        ua_info = parse_user_agent(user_agent) if user_agent else {}
        session = UserSession(
            user_id=user.id,
            token=access_token,
            refresh_token=refresh_token,
            ip_address=ip_address,
            user_agent=user_agent,
            device=ua_info.get("device"),
            expires_at=datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        )
        self.db.add(session)

        await self._record_login_attempt(user.id, ip_address, user_agent, True, None)

        logger.info(f"User logged in: {user.email}")
        return user, access_token, refresh_token

    async def refresh_token(self, refresh_token: str) -> Tuple[str, str]:
        payload = verify_token(refresh_token, "refresh")
        if not payload:
            raise ValueError("Invalid or expired refresh token")

        user_id = payload.get("sub")
        result = await self.db.execute(
            select(UserSession).where(
                and_(
                    UserSession.refresh_token == refresh_token,
                    UserSession.is_active == True,
                )
            )
        )
        session = result.scalar_one_or_none()
        if not session:
            raise ValueError("Session not found or revoked")

        result = await self.db.execute(
            select(User).where(User.id == int(user_id))
        )
        user = result.scalar_one_or_none()
        if not user or not user.is_active:
            raise ValueError("User not found or inactive")

        new_access = create_access_token({"sub": str(user.id)})
        new_refresh = create_refresh_token({"sub": str(user.id)})

        session.token = new_access
        session.refresh_token = new_refresh
        await self.db.flush()

        return new_access, new_refresh

    async def logout(self, user_id: int, token: str) -> None:
        result = await self.db.execute(
            select(UserSession).where(
                and_(
                    UserSession.user_id == user_id,
                    UserSession.token == token,
                    UserSession.is_active == True,
                )
            )
        )
        session = result.scalar_one_or_none()
        if session:
            session.is_active = False
            await self.db.flush()

    async def verify_email(self, token: str) -> bool:
        from app.core.cache import redis_cache
        data = await redis_cache.get(f"verify:{token}")
        if not data:
            raise ValueError("Invalid or expired verification token")

        result = await self.db.execute(
            select(User).where(User.id == data["user_id"])
        )
        user = result.scalar_one_or_none()
        if not user:
            raise ValueError("User not found")

        user.is_verified = True
        await self.db.flush()
        await redis_cache.delete(f"verify:{token}")
        return True

    async def forgot_password(self, email: str) -> None:
        result = await self.db.execute(
            select(User).where(User.email == email)
        )
        user = result.scalar_one_or_none()
        if not user:
            return

        reset_token = generate_password_reset_token()
        from app.core.cache import redis_cache
        await redis_cache.set(
            f"reset:{reset_token}",
            {"user_id": user.id, "email": user.email},
            expire=3600,
        )

        logger.info(f"Password reset token generated for {email}")

    async def reset_password(self, token: str, new_password: str) -> bool:
        from app.core.cache import redis_cache
        data = await redis_cache.get(f"reset:{token}")
        if not data:
            raise ValueError("Invalid or expired reset token")

        result = await self.db.execute(
            select(User).where(User.id == data["user_id"])
        )
        user = result.scalar_one_or_none()
        if not user:
            raise ValueError("User not found")

        user.password_hash = get_password_hash(new_password)
        await self.db.flush()
        await redis_cache.delete(f"reset:{token}")
        return True

    async def setup_mfa(self, user_id: int) -> dict:
        result = await self.db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        if not user:
            raise ValueError("User not found")

        secret = generate_mfa_secret()
        uri = get_mfa_uri(secret, user.email)
        qrcode = generate_mfa_qrcode(uri)

        user.mfa_secret = secret
        await self.db.flush()

        return {"secret": secret, "uri": uri, "qrcode": qrcode}

    async def verify_mfa(self, user_id: int, code: str) -> bool:
        result = await self.db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        if not user or not user.mfa_secret:
            raise ValueError("MFA not set up")

        if not verify_mfa_code(user.mfa_secret, code):
            raise ValueError("Invalid MFA code")

        user.mfa_enabled = True
        await self.db.flush()
        return True

    async def disable_mfa(self, user_id: int, code: str) -> bool:
        result = await self.db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        if not user:
            raise ValueError("User not found")

        if user.mfa_enabled and user.mfa_secret:
            if not verify_mfa_code(user.mfa_secret, code):
                raise ValueError("Invalid MFA code")

        user.mfa_enabled = False
        user.mfa_secret = None
        await self.db.flush()
        return True

    async def get_user_sessions(self, user_id: int) -> List[UserSession]:
        result = await self.db.execute(
            select(UserSession).where(
                and_(
                    UserSession.user_id == user_id,
                    UserSession.is_active == True,
                )
            ).order_by(UserSession.created_at.desc())
        )
        return list(result.scalars().all())

    async def revoke_session(self, user_id: int, session_id: int) -> bool:
        result = await self.db.execute(
            select(UserSession).where(
                and_(
                    UserSession.id == session_id,
                    UserSession.user_id == user_id,
                )
            )
        )
        session = result.scalar_one_or_none()
        if not session:
            raise ValueError("Session not found")
        session.is_active = False
        await self.db.flush()
        return True

    async def get_login_history(self, user_id: int, limit: int = 20) -> List[LoginHistory]:
        result = await self.db.execute(
            select(LoginHistory).where(
                LoginHistory.user_id == user_id
            ).order_by(LoginHistory.created_at.desc()).limit(limit)
        )
        return list(result.scalars().all())

    async def _record_login_attempt(
        self, user_id: Optional[int], ip_address: Optional[str],
        user_agent: Optional[str], is_successful: bool,
        failure_reason: Optional[str] = None,
    ) -> None:
        ua_info = parse_user_agent(user_agent) if user_agent else {}
        login = LoginHistory(
            user_id=user_id or 0,
            ip_address=ip_address,
            user_agent=user_agent,
            device=ua_info.get("device"),
            location=ua_info.get("location"),
            is_successful=is_successful,
            failure_reason=failure_reason,
        )
        self.db.add(login)
        await self.db.flush()
