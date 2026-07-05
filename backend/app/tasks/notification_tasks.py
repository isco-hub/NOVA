from app.tasks.celery_app import celery_app
from app.core.logging import logger


@celery_app.task(name="send_push_notification")
def send_push_notification_task(user_id: str, title: str, message: str):
    logger.info(f"Push notification to {user_id}: {title} - {message}")


@celery_app.task(name="send_sms_notification")
def send_sms_notification_task(phone: str, message: str):
    logger.info(f"SMS to {phone}: {message}")


@celery_app.task(name="send_email_notification")
def send_email_notification_task(email: str, subject: str, message: str):
    logger.info(f"Email to {email}: {subject}")
