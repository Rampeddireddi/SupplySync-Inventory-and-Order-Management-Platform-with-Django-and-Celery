"""Sales Order Celery tasks."""
import logging
from celery import shared_task
from django.utils import timezone

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def process_sales_order_created_event(self, order_id: int, created_by_user_id: int):
    """Event task fired after a sales order is created."""
    try:
        logger.info(
            'EVENT [sales-order-created]: order_id=%s, created_by=%s',
            order_id, created_by_user_id,
        )
    except Exception as exc:
        logger.error('process_sales_order_created_event failed: %s', exc)
        raise self.retry(exc=exc, countdown=2 ** self.request.retries)


@shared_task(bind=True, max_retries=3)
def process_sales_order_cancelled_event(self, order_id: int):
    """Event task fired after a sales order is cancelled."""
    try:
        logger.info(
            'EVENT [sales-order-cancelled]: order_id=%s',
            order_id,
        )
    except Exception as exc:
        logger.error('process_sales_order_cancelled_event failed: %s', exc)
        raise self.retry(exc=exc, countdown=2 ** self.request.retries)


@shared_task
def generate_daily_operations_summary():
    """
    Periodic task: runs every day at midnight (Asia/Kolkata).
    Logs summary of daily operations.
    """
    from datetime import date
    today = date.today()

    try:
        from apps.purchase_orders.models import PurchaseOrder, PurchaseOrderStatus
        from apps.sales_orders.models import SalesOrder

        new_pos = PurchaseOrder.objects.filter(created_at__date=today).count()
        pos_received = PurchaseOrder.objects.filter(
            status=PurchaseOrderStatus.RECEIVED,
            updated_at__date=today,
        ).count()
        new_sos = SalesOrder.objects.filter(created_at__date=today).count()

        logger.info(
            'DAILY SUMMARY: Date=%s, New POs=%s, POs Received=%s, New Sales Orders=%s',
            today, new_pos, pos_received, new_sos,
        )
    except Exception as exc:
        logger.error('generate_daily_operations_summary failed: %s', exc)
