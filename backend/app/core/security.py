from datetime import datetime, timedelta, timezone
from typing import Optional, Any
from jose import jwt, JWTError
from passlib.context import CryptContext
import pyotp
import qrcode
import io
import base64
from app.core.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(subject: str, extra_claims: Optional[dict] = None) -> str:
    now = datetime.now(timezone.utc)
    claims = {
        "sub": subject,
        "iat": now,
        "exp": now + timedelta(seconds=settings.JWT_ACCESS_TOKEN_EXPIRE_SECONDS),
        "type": "access",
    }
    if extra_claims:
        claims.update(extra_claims)
    return jwt.encode(claims, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_refresh_token(subject: str) -> str:
    now = datetime.now(timezone.utc)
    claims = {
        "sub": subject,
        "iat": now,
        "exp": now + timedelta(seconds=settings.JWT_REFRESH_TOKEN_EXPIRE_SECONDS),
        "type": "refresh",
    }
    return jwt.encode(claims, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str) -> Optional[dict]:
    try:
        return jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    except JWTError:
        return None


def generate_mfa_secret() -> str:
    return pyotp.random_base32()


def get_mfa_uri(secret: str, email: str) -> str:
    return pyotp.totp.TOTP(secret).provisioning_uri(name=email, issuer_name=settings.APP_NAME)


def generate_mfa_qr_base64(secret: str, email: str) -> str:
    uri = get_mfa_uri(secret, email)
    qr = qrcode.make(uri)
    buf = io.BytesIO()
    qr.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


def verify_mfa_token(secret: str, token: str) -> bool:
    totp = pyotp.TOTP(secret)
    return totp.verify(token)


def generate_otp() -> str:
    import random
    return str(random.randint(100000, 999999))


def create_secure_cookie_data(data: dict) -> str:
    import json
    from cryptography.fernet import Fernet
    key = base64.urlsafe_b64encode(settings.JWT_SECRET_KEY.encode()[:32].ljust(32, b'\0'))
    f = Fernet(key)
    return f.encrypt(json.dumps(data).encode()).decode()


def decrypt_secure_cookie(encrypted: str) -> Optional[dict]:
    try:
        from cryptography.fernet import Fernet
        import json
        key = base64.urlsafe_b64encode(settings.JWT_SECRET_KEY.encode()[:32].ljust(32, b'\0'))
        f = Fernet(key)
        return json.loads(f.decrypt(encrypted.encode()).decode())
    except Exception:
        return None
