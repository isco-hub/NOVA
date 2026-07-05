from typing import Optional, List
from app.core.config import settings
from app.core.logging import logger


async def send_email(to: str, subject: str, body: str, html: Optional[str] = None) -> bool:
    if not settings.SMTP_USER or not settings.SMTP_PASSWORD:
        logger.warning(f"SMTP not configured. Skipping email to {to}: {subject}")
        return False
    try:
        import aiosmtplib
        from email.mime.text import MIMEText
        from email.mime.multipart import MIMEMultipart

        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = settings.SMTP_FROM_EMAIL
        msg["To"] = to

        msg.attach(MIMEText(body, "plain"))
        if html:
            msg.attach(MIMEText(html, "html"))

        await aiosmtplib.send(
            msg,
            hostname=settings.SMTP_HOST,
            port=settings.SMTP_PORT,
            username=settings.SMTP_USER,
            password=settings.SMTP_PASSWORD,
            use_tls=settings.SMTP_PORT == 465,
        )
        logger.info(f"Email sent to {to}: {subject}")
        return True
    except Exception as e:
        logger.error(f"Failed to send email to {to}: {e}")
        return False


async def send_verification_email(to: str, token: str) -> bool:
    link = f"{settings.APP_URL}/verify-email?token={token}" if hasattr(settings, 'APP_URL') else f"http://localhost:3000/verify-email?token={token}"
    return await send_email(
        to=to, subject=f"Verify your {settings.APP_NAME} account",
        body=f"Please verify your email by clicking: {link}",
        html=f"<p>Please verify your email by clicking: <a href='{link}'>Verify Email</a></p>",
    )


async def send_password_reset_email(to: str, token: str) -> bool:
    link = f"{settings.APP_URL}/reset-password?token={token}" if hasattr(settings, 'APP_URL') else f"http://localhost:3000/reset-password?token={token}"
    return await send_email(
        to=to, subject=f"Reset your {settings.APP_NAME} password",
        body=f"Reset your password by clicking: {link}",
        html=f"<p>Reset your password by clicking: <a href='{link}'>Reset Password</a></p>",
    )


async def send_order_confirmation(to: str, order_number: str) -> bool:
    return await send_email(
        to=to, subject=f"Order {order_number} Confirmed",
        body=f"Your order {order_number} has been confirmed.",
    )


async def send_shipping_update(to: str, order_number: str, tracking_number: str) -> bool:
    return await send_email(
        to=to, subject=f"Shipping Update - {order_number}",
        body=f"Your order {order_number} has been shipped. Tracking: {tracking_number}",
    )


async def send_welcome_email(to: str, name: str) -> bool:
    return await send_email(
        to=to, subject=f"Welcome to {settings.APP_NAME}!",
        body=f"Hi {name}, welcome to {settings.APP_NAME}!",
    )
