from app.tasks.celery_app import celery_app
from app.core.logging import logger


@celery_app.task(name="track_product_view")
def track_product_view_task(product_id: str, user_id: str = None, session_id: str = None):
    logger.info(f"Tracked view for product {product_id}")


@celery_app.task(name="track_search")
def track_search_task(query: str, user_id: str = None, results_count: int = 0):
    logger.info(f"Tracked search: {query} ({results_count} results)")


@celery_app.task(name="update_product_stats")
def update_product_stats_task(product_id: str):
    logger.info(f"Updated stats for product {product_id}")


@celery_app.task(name="generate_daily_report")
def generate_daily_report_task():
    logger.info("Generating daily report...")
