from typing import Optional
from decimal import Decimal
from pydantic import BaseModel


class CreatePaymentIntentRequest(BaseModel):
    order_id: str
    provider: str = "stripe"


class ConfirmPaymentRequest(BaseModel):
    payment_intent_id: str
    transaction_id: str


class PaymentResponse(BaseModel):
    id: str
    order_id: str
    amount: Decimal
    currency: str
    provider: str
    status: str
    transaction_id: Optional[str]

    model_config = {"from_attributes": True}


class RefundRequest(BaseModel):
    payment_id: str
    amount: Optional[Decimal] = None
    reason: Optional[str] = None
