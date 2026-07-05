from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from decimal import Decimal
from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.config import settings
from app.models.user import User
from app.models.order import Order, PaymentStatus
from app.models.payment import Payment, PaymentProvider
from app.schemas.payment import (
    CreatePaymentIntentRequest, ConfirmPaymentRequest, PaymentResponse, RefundRequest,
)

router = APIRouter()


@router.post("/create-intent")
async def create_payment_intent(
    data: CreatePaymentIntentRequest,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    order_result = await db.execute(select(Order).where(Order.id == data.order_id, Order.user_id == user.id))
    order = order_result.scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    payment = Payment(
        order_id=order.id, user_id=user.id,
        amount=order.total, currency=order.currency,
        provider=data.provider,
    )
    db.add(payment)
    await db.flush()
    return PaymentResponse(
        id=str(payment.id), order_id=str(payment.order_id),
        amount=payment.amount, currency=payment.currency,
        provider=payment.provider.value, status=payment.status.value,
    )


@router.post("/confirm")
async def confirm_payment(
    data: ConfirmPaymentRequest,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(select(Payment).where(Payment.id == data.payment_intent_id, Payment.user_id == user.id))
    payment = result.scalar_one_or_none()
    if not payment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payment not found")
    payment.status = PaymentStatus.COMPLETED
    payment.transaction_id = data.transaction_id
    order = await db.get(Order, payment.order_id)
    if order:
        order.payment_status = PaymentStatus.COMPLETED
    return PaymentResponse(
        id=str(payment.id), order_id=str(payment.order_id),
        amount=payment.amount, currency=payment.currency,
        provider=payment.provider.value, status=payment.status.value,
        transaction_id=payment.transaction_id,
    )


@router.get("/methods")
async def get_payment_methods():
    return {
        "methods": [
            {"id": "stripe", "name": "Stripe", "active": bool(settings.STRIPE_SECRET_KEY)},
            {"id": "paypal", "name": "PayPal", "active": bool(settings.PAYPAL_CLIENT_ID)},
            {"id": "flutterwave", "name": "Flutterwave", "active": bool(settings.FLUTTERWAVE_SECRET_KEY)},
            {"id": "paystack", "name": "Paystack", "active": bool(settings.PAYSTACK_SECRET_KEY)},
            {"id": "mobile_money", "name": "Mobile Money", "active": True},
            {"id": "apple_pay", "name": "Apple Pay", "active": False},
            {"id": "google_pay", "name": "Google Pay", "active": False},
        ]
    }


@router.post("/refund")
async def refund_payment(
    data: RefundRequest,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(select(Payment).where(Payment.id == data.payment_id))
    payment = result.scalar_one_or_none()
    if not payment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payment not found")
    if payment.status != PaymentStatus.COMPLETED:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Payment not completed")
    payment.status = PaymentStatus.REFUNDED
    return {"success": True, "message": "Refund processed"}
