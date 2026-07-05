from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel


class AddressCreate(BaseModel):
    label: str = "Home"
    first_name: str
    last_name: str
    phone: Optional[str] = None
    street: str
    street2: Optional[str] = None
    city: str
    state: str
    postal_code: Optional[str] = None
    country: str
    is_default: bool = False


class AddressUpdate(BaseModel):
    label: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    phone: Optional[str] = None
    street: Optional[str] = None
    street2: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    postal_code: Optional[str] = None
    country: Optional[str] = None
    is_default: Optional[bool] = None


class AddressResponse(BaseModel):
    id: str
    label: str
    first_name: str
    last_name: str
    phone: Optional[str]
    street: str
    street2: Optional[str]
    city: str
    state: str
    postal_code: Optional[str]
    country: str
    is_default: bool
    created_at: datetime

    model_config = {"from_attributes": True}
