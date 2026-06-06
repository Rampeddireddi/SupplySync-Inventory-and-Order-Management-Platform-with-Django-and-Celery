"""
Celery tasks for inventory events.
"""
import logging
from celery import shared_task
from django.core.cache import cache
from django.utils import timezone

from core.constants import LOW_STOCK_KEY

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def process_inventory_updated_event(
    self, product_id: int, warehouse_id: int, transaction_type: str, quantity: int
):
    """
    Event task fired after every inventory adjustment.
    Logs the event and checks for low stock.
    """
    try:
        logger.info(
            'EVENT [inventory-updated]: product_id=%s, warehouse_id=%s, type=%s, qty=%s',
            product_id, warehouse_id, transaction_type, quantity,
        )
        from apps.inventory.services import check_and_publish_low_stock_alert
        check_and_publish_low_stock_alert(product_id, warehouse_id)
    except Exception as exc:
        logger.error('process_inventory_updated_event failed: %s', exc)
        raise self.retry(exc=exc, countdown=2 ** self.request.retries)


@shared_task(bind=True, max_retries=3)
def process_inventory_transfer_event(
    self, product_id: int, source_warehouse_id: int, destination_warehouse_id: int, quantity: int
):
    """
    Event task fired after every inventory transfer.
    """
    try:
        logger.info(
            'EVENT [inventory-transfer-initiated]: product_id=%s, from=%s, to=%s, qty=%s',
            product_id, source_warehouse_id, destination_warehouse_id, quantity,
        )
    except Exception as exc:
        logger.error('process_inventory_transfer_event failed: %s', exc)
        raise self.retry(exc=exc, countdown=2 ** self.request.retries)


@shared_task
def auto_invalidate_low_stock_cache():
    """
    Periodic task: runs every 5 minutes.
    Deletes the inventory:low-stock cache key to force fresh query.
    """
    cache.delete(LOW_STOCK_KEY)
    logger.info('Auto-invalidated low-stock cache key: %s', LOW_STOCK_KEY)
