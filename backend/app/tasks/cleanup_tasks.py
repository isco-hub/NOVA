from app.tasks.celery_app import celery_app
from app.core.logging import logger


@celery_app.task(name="cleanup_expired_sessions")
def cleanup_expired_sessions_task():
    from datetime import datetime, timezone
    logger.info("Cleaning up expired sessions...")


@celery_app.task(name="cleanup_unused_carts")
def cleanup_unused_carts_task():
    logger.info("Cleaning up unused carts...")
