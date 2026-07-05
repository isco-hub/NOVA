from datetime import datetime, timezone
from typing import Optional, Dict, Any
import logging
import json

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.payment import Payment, PaymentProvider, PaymentStatus
from app.models.order import Order, OrderStatus
from app.core.config import settings

logger = logging.getLogger(__name__)


class PaymentService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_payment_intent(self, order_id: int, user_id: int,
                                    provider: str) -> dict:
        result = await self.db.execute(
            select(Order).where(
                and_(Order.id == order_id, Order.user_id == user_id)
            )
        )
        order = result.scalar_one_or_none()
        if not order:
            raise ValueError("Order not found")

        existing_payment = await self.db.execute(
            select(Payment).where(
                and_(
                    Payment.order_id == order_id,
                    Payment.status == PaymentStatus.PENDING.value,
                )
            )
        )
        existing = existing_payment.scalar_one_or_none()
        if existing:
            raise ValueError("Payment already in progress for this order")

        payment = Payment(
            order_id=order_id,
            user_id=user_id,
            amount=order.total,
            currency=order.currency,
            provider=provider,
            status=PaymentStatus.PENDING.value,
            metadata={"order_number": order.order_number},
        )
        self.db.add(payment)
        await self.db.flush()

        if provider == PaymentProvider.STRIPE.value:
            return await self._create_stripe_intent(payment, order)
        elif provider == PaymentProvider.PAYPAL.value:
            return await self._create_paypal_order(payment, order)
        elif provider == PaymentProvider.FLUTTERWAVE.value:
            return await self._create_flutterwave_charge(payment, order)
        elif provider == PaymentProvider.PAYSTACK.value:
            return await self._create_paystack_charge(payment, order)
        else:
            raise ValueError(f"Unsupported payment provider: {provider}")

    async def confirm_payment(self, payment_id: int, transaction_id: str,
                              gateway_response: Optional[dict] = None) -> Payment:
        result = await self.db.execute(
            select(Payment).where(Payment.id == payment_id)
        )
        payment = result.scalar_one_or_none()
        if not payment:
            raise ValueError("Payment not found")

        payment.status = PaymentStatus.COMPLETED.value
        payment.transaction_id = transaction_id
        payment.gateway_response = gateway_response
        await self.db.flush()

        order_result = await self.db.execute(
            select(Order).where(Order.id == payment.order_id)
        )
        order = order_result.scalar_one_or_none()
        if order:
            order.payment_status = PaymentStatus.COMPLETED.value
            order.status = OrderStatus.CONFIRMED.value
            await self.db.flush()

        logger.info(f"Payment confirmed for order {payment.order_id}: {transaction_id}")
        return payment

    async def process_refund(self, payment_id: int, amount: Optional[float] = None,
                             reason: Optional[str] = None) -> Payment:
        result = await self.db.execute(
            select(Payment).where(Payment.id == payment_id)
        )
        payment = result.scalar_one_or_none()
        if not payment:
            raise ValueError("Payment not found")

        if payment.status != PaymentStatus.COMPLETED.value:
            raise ValueError("Payment is not completed")

        refund_amount = amount or payment.amount

        if payment.provider == PaymentProvider.STRIPE.value:
            await self._process_stripe_refund(payment, refund_amount)
        elif payment.provider == PaymentProvider.PAYPAL.value:
            await self._process_paypal_refund(payment, refund_amount)

        payment.status = PaymentStatus.REFUNDED.value
        payment.gateway_response = {
            "refund_amount": refund_amount,
            "refund_reason": reason,
            "refunded_at": datetime.now(timezone.utc).isoformat(),
        }
        await self.db.flush()

        order_result = await self.db.execute(
            select(Order).where(Order.id == payment.order_id)
        )
        order = order_result.scalar_one_or_none()
        if order:
            order.payment_status = PaymentStatus.REFUNDED.value
            order.status = OrderStatus.REFUNDED.value
            await self.db.flush()

        logger.info(f"Refund processed for payment {payment_id}: {refund_amount}")
        return payment

    async def handle_webhook(self, provider: str, payload: dict) -> dict:
        if provider == "stripe":
            return await self._handle_stripe_webhook(payload)
        elif provider == "paypal":
            return await self._handle_paypal_webhook(payload)
        elif provider == "flutterwave":
            return await self._handle_flutterwave_webhook(payload)
        elif provider == "paystack":
            return await self._handle_paystack_webhook(payload)
        else:
            raise ValueError(f"Unknown provider: {provider}")

    async def _create_stripe_intent(self, payment: Payment, order: Order) -> dict:
        try:
            import stripe
            stripe.api_key = settings.STRIPE_SECRET_KEY
            intent = stripe.PaymentIntent.create(
                amount=int(payment.amount * 100),
                currency=payment.currency.lower(),
                metadata={"payment_id": str(payment.id), "order_id": str(order.id)},
            )
            payment.transaction_id = intent.id
            await self.db.flush()
            return {
                "payment_id": payment.id,
                "client_secret": intent.client_secret,
                "intent_id": intent.id,
                "amount": payment.amount,
                "currency": payment.currency,
            }
        except Exception as e:
            logger.error(f"Stripe intent creation failed: {e}")
            raise ValueError(f"Stripe error: {str(e)}")

    async def _create_paypal_order(self, payment: Payment, order: Order) -> dict:
        return {
            "payment_id": payment.id,
            "amount": payment.amount,
            "currency": payment.currency,
            "approval_url": f"{settings.FRONTEND_URL}/checkout/paypal/{payment.id}",
        }

    async def _create_flutterwave_charge(self, payment: Payment, order: Order) -> dict:
        return {
            "payment_id": payment.id,
            "amount": payment.amount,
            "currency": payment.currency,
            "reference": f"NOVA-{payment.id}-{datetime.now(timezone.utc).timestamp()}",
        }

    async def _create_paystack_charge(self, payment: Payment, order: Order) -> dict:
        return {
            "payment_id": payment.id,
            "amount": payment.amount,
            "currency": payment.currency,
            "reference": f"NOVA-{payment.id}-{datetime.now(timezone.utc).timestamp()}",
        }

    async def _process_stripe_refund(self, payment: Payment, amount: float) -> None:
        try:
            import stripe
            stripe.api_key = settings.STRIPE_SECRET_KEY
            stripe.Refund.create(
                payment_intent=payment.transaction_id,
                amount=int(amount * 100),
            )
        except Exception as e:
            logger.error(f"Stripe refund failed: {e}")
            raise ValueError(f"Stripe refund error: {str(e)}")

    async def _process_paypal_refund(self, payment: Payment, amount: float) -> None:
        pass

    async def _handle_stripe_webhook(self, payload: dict) -> dict:
        event_type = payload.get("type")
        data = payload.get("data", {}).get("object", {})

        if event_type == "payment_intent.succeeded":
            intent_id = data.get("id")
            payment_result = await self.db.execute(
                select(Payment).where(Payment.transaction_id == intent_id)
            )
            payment = payment_result.scalar_one_or_none()
            if payment and payment.status == PaymentStatus.PENDING.value:
                await self.confirm_payment(payment.id, intent_id, payload)

        elif event_type == "payment_intent.payment_failed":
            intent_id = data.get("id")
            payment_result = await self.db.execute(
                select(Payment).where(Payment.transaction_id == intent_id)
            )
            payment = payment_result.scalar_one_or_none()
            if payment:
                payment.status = PaymentStatus.FAILED.value
                payment.gateway_response = payload
                await self.db.flush()

        return {"status": "received"}

    async def _handle_paypal_webhook(self, payload: dict) -> dict:
        return {"status": "received"}

    async def _handle_flutterwave_webhook(self, payload: dict) -> dict:
        return {"status": "received"}

    async def _handle_paystack_webhook(self, payload: dict) -> dict:
        return {"status": "received"}
