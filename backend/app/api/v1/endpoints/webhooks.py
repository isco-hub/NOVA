from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.core.config import settings
from app.models.payment import Payment, PaymentStatus
from app.models.order import Order

router = APIRouter()


@router.post("/stripe")
async def stripe_webhook(request: Request, db: Annotated[AsyncSession, Depends(get_db)]):
    payload = await request.json()
    event_type = payload.get("type", "")
    if event_type == "payment_intent.succeeded":
        payment_intent = payload.get("data", {}).get("object", {})
        transaction_id = payment_intent.get("id")
        result = await db.execute(select(Payment).where(Payment.transaction_id == transaction_id))
        payment = result.scalar_one_or_none()
        if payment:
            payment.status = PaymentStatus.COMPLETED
            order = await db.get(Order, payment.order_id)
            if order:
                order.payment_status = PaymentStatus.COMPLETED
    elif event_type == "payment_intent.payment_failed":
        pass
    return {"received": True}


@router.post("/paypal")
async def paypal_webhook(request: Request, db: Annotated[AsyncSession, Depends(get_db)]):
    payload = await request.json()
    event_type = payload.get("event_type", "")
    if event_type == "PAYMENT.CAPTURE.COMPLETED":
        resource = payload.get("resource", {})
        transaction_id = resource.get("id")
        result = await db.execute(select(Payment).where(Payment.transaction_id == transaction_id))
        payment = result.scalar_one_or_none()
        if payment:
            payment.status = PaymentStatus.COMPLETED
            order = await db.get(Order, payment.order_id)
            if order:
                order.payment_status = PaymentStatus.COMPLETED
    return {"received": True}


@router.post("/flutterwave")
async def flutterwave_webhook(request: Request, db: Annotated[AsyncSession, Depends(get_db)]):
    payload = await request.json()
    status = payload.get("status", "")
    if status == "successful":
        transaction_id = payload.get("tx_ref", "")
        result = await db.execute(select(Payment).where(Payment.transaction_id == transaction_id))
        payment = result.scalar_one_or_none()
        if payment:
            payment.status = PaymentStatus.COMPLETED
    return {"received": True}


@router.post("/paystack")
async def paystack_webhook(request: Request, db: Annotated[AsyncSession, Depends(get_db)]):
    payload = await request.json()
    event = payload.get("event", "")
    if event == "charge.success":
        data = payload.get("data", {})
        transaction_id = data.get("reference", "")
        result = await db.execute(select(Payment).where(Payment.transaction_id == transaction_id))
        payment = result.scalar_one_or_none()
        if payment:
            payment.status = PaymentStatus.COMPLETED
    return {"received": True}
