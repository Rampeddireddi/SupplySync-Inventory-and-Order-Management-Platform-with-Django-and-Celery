"""Purchase Order Celery tasks."""
import logging
from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def process_purchase_order_received_event(self, po_id: int, received_by_user_id: int):
    """Event task fired after a purchase order is received."""
    try:
        logger.info(
            'EVENT [purchase-order-received]: po_id=%s, received_by=%s',
            po_id, received_by_user_id,
        )
    except Exception as exc:
        logger.error('process_purchase_order_received_event failed: %s', exc)
        raise self.retry(exc=exc, countdown=2 ** self.request.retries)
