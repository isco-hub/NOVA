from typing import Optional
from datetime import datetime
from pydantic import BaseModel, EmailStr, Field


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class TokenRefresh(BaseModel):
    refresh_token: str


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=100)
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    phone: Optional[str] = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str
    remember_me: bool = False


class LoginResponse(BaseModel):
    user: "UserResponse"
    tokens: TokenResponse


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    password: str = Field(..., min_length=8, max_length=100)


class VerifyEmailRequest(BaseModel):
    token: str


class MFASetupResponse(BaseModel):
    secret: str
    qr_code: str


class MFAVerifyRequest(BaseModel):
    token: str


class MFADisableRequest(BaseModel):
    token: str


class OAuthRequest(BaseModel):
    provider: str
    code: str
    redirect_uri: str


class SessionResponse(BaseModel):
    id: str
    device: Optional[str]
    ip_address: Optional[str]
    location: Optional[str]
    is_active: bool
    created_at: datetime
    expires_at: Optional[datetime]


class LoginHistoryResponse(BaseModel):
    id: str
    ip_address: Optional[str]
    device: Optional[str]
    location: Optional[str]
    is_successful: bool
    failure_reason: Optional[str]
    created_at: datetime


from app.schemas.user import UserResponse
LoginResponse.model_rebuild()
