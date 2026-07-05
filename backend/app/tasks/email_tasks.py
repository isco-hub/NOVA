from app.tasks.celery_app import celery_app
from app.services.email_service import (
    send_verification_email,
    send_password_reset_email,
    send_order_confirmation,
    send_welcome_email,
)


@celery_app.task(name="send_verification_email")
def send_verification_email_task(email: str, token: str):
    import asyncio
    asyncio.run(send_verification_email(email, token))


@celery_app.task(name="send_password_reset_email")
def send_password_reset_email_task(email: str, token: str):
    import asyncio
    asyncio.run(send_password_reset_email(email, token))


@celery_app.task(name="send_order_confirmation_email")
def send_order_confirmation_email_task(email: str, order_number: str):
    import asyncio
    asyncio.run(send_order_confirmation(email, order_number))


@celery_app.task(name="send_welcome_email")
def send_welcome_email_task(email: str, name: str):
    import asyncio
    asyncio.run(send_welcome_email(email, name))
