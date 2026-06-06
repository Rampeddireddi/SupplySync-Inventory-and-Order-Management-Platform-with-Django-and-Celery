"""
Sales Order business logic.
Stock reservation uses select_for_update() + transaction.atomic().
"""
import logging
import random
import string
from django.db import transaction
from django.utils import timezone

from core.exceptions import (
    ResourceNotFoundException,
    InsufficientInventoryException,
    InvalidOperationException,
)

from apps.inventory.models import Inventory
from apps.products.models import Product
from apps.warehouses.models import Warehouse
from .models import SalesOrder, SalesOrderItem, SalesOrderStatus

logger = logging.getLogger(__name__)


def _generate_order_number() -> str:
    """Generate a unique sales order number."""
    import uuid
    suffix = str(uuid.uuid4()).replace('-', '')[:8].upper()
    from django.utils import timezone
    today = timezone.now().strftime('%Y%m%d')
    return f'SO-{today}-{suffix}'


def create_sales_order(data: dict, created_by_user_id: int) -> SalesOrder:
    """
    Create a sales order with inventory reservation.
    Uses select_for_update() + transaction.atomic() for concurrency safety.
    """
    items_data = data.get('items', [])
    warehouse_id = data['warehouse']

    try:
        warehouse = Warehouse.objects.get(pk=warehouse_id)
    except Warehouse.DoesNotExist:
        raise ResourceNotFoundException(f'Warehouse with id {warehouse_id} not found.')

    with transaction.atomic():
        # Check stock and lock inventory records
        short_items = []
        inventory_locks = {}

        for item in items_data:
            product_id = item['product']
            qty = item['quantity']

            try:
                inv = Inventory.objects.select_for_update().get(
                    product_id=product_id, warehouse_id=warehouse_id
                )
            except Inventory.DoesNotExist:
                try:
                    product = Product.objects.get(pk=product_id)
                except Product.DoesNotExist:
                    raise ResourceNotFoundException(f'Product with id {product_id} not found.')
                short_items.append({
                    'product_id': product_id,
                    'sku': product.sku,
                    'requested_quantity': qty,
                    'available_quantity': 0,
                })
                continue

            if inv.quantity_available < qty:
                short_items.append({
                    'product_id': product_id,
                    'sku': inv.product.sku,
                    'requested_quantity': qty,
                    'available_quantity': inv.quantity_available,
                })
            else:
                inventory_locks[product_id] = inv

        if short_items:
            from rest_framework.exceptions import APIException
            from rest_framework import status as http_status

            class InsufficientStockException(APIException):
                status_code = 422
                default_code = 'INSUFFICIENT_STOCK_FOR_ORDER'
                default_detail = 'Insufficient stock for one or more items.'

            exc = InsufficientStockException()
            exc.detail = {
                'error_code': 'INSUFFICIENT_STOCK_FOR_ORDER',
                'message': 'Insufficient stock for one or more items.',
                'short_items': short_items,
            }
            raise exc

        # Create the order
        order_number = _generate_order_number()
        total_amount = sum(
            item['quantity'] * item['unit_price'] for item in items_data
        )

        so = SalesOrder.objects.create(
            order_number=order_number,
            customer_name=data['customer_name'],
            customer_email=data['customer_email'],
            customer_phone=data['customer_phone'],
            shipping_address=data['shipping_address'],
            warehouse=warehouse,
            status=SalesOrderStatus.CONFIRMED,
            total_amount=total_amount,
            created_by_id=created_by_user_id,
            notes=data.get('notes'),
        )

        # Create items and reserve inventory
        for item in items_data:
            product_id = item['product']
            qty = item['quantity']
            unit_price = item['unit_price']

            SalesOrderItem.objects.create(
                sales_order=so,
                product_id=product_id,
                quantity=qty,
                unit_price=unit_price,
                total_price=qty * unit_price,
            )

            # Reserve inventory
            inv = inventory_locks[product_id]
            inv.quantity_available -= qty
            inv.quantity_reserved += qty
            inv.save(update_fields=['quantity_available', 'quantity_reserved', 'last_updated_at'])

    # Dispatch Celery event
    from .tasks import process_sales_order_created_event
    process_sales_order_created_event.delay(
        order_id=so.id,
        created_by_user_id=created_by_user_id,
    )

    return so


def dispatch_sales_order(so_id: int) -> SalesOrder:
    """Mark a sales order as DISPATCHED and create OUTBOUND inventory transactions."""
    try:
        so = SalesOrder.objects.prefetch_related('items__product').get(pk=so_id)
    except SalesOrder.DoesNotExist:
        raise ResourceNotFoundException(f'Sales Order with id {so_id} not found.')

    if so.status != SalesOrderStatus.CONFIRMED:
        raise InvalidOperationException(
            f'Only CONFIRMED sales orders can be dispatched. Current status: {so.status}'
        )

    with transaction.atomic():
        from apps.inventory.models import InventoryTransaction, TransactionType
        from django.conf import settings

        so.status = SalesOrderStatus.DISPATCHED
        so.dispatched_at = timezone.now()
        so.save(update_fields=['status', 'dispatched_at'])

        for item in so.items.all():
            # Decrease quantity_reserved
            inv = Inventory.objects.select_for_update().get(
                product_id=item.product_id, warehouse_id=so.warehouse_id
            )
            inv.quantity_reserved -= item.quantity
            inv.save(update_fields=['quantity_reserved', 'last_updated_at'])

            # Create OUTBOUND transaction
            InventoryTransaction.objects.create(
                product=item.product,
                warehouse=so.warehouse,
                transaction_type=TransactionType.OUTBOUND,
                quantity=item.quantity,
                reference_id=so.order_number,
                performed_by=so.created_by,
                notes=f'Dispatched for Sales Order {so.order_number}',
            )

    return so


def deliver_sales_order(so_id: int) -> SalesOrder:
    """Mark a DISPATCHED order as DELIVERED."""
    try:
        so = SalesOrder.objects.get(pk=so_id)
    except SalesOrder.DoesNotExist:
        raise ResourceNotFoundException(f'Sales Order with id {so_id} not found.')

    if so.status != SalesOrderStatus.DISPATCHED:
        raise InvalidOperationException(
            f'Only DISPATCHED sales orders can be marked delivered. Current status: {so.status}'
        )

    so.status = SalesOrderStatus.DELIVERED
    so.delivered_at = timezone.now()
    so.save(update_fields=['status', 'delivered_at'])
    return so


def cancel_sales_order(so_id: int, reason: str) -> SalesOrder:
    """
    Cancel a sales order.
    Releases reserved inventory for CONFIRMED orders.
    """
    try:
        so = SalesOrder.objects.prefetch_related('items').get(pk=so_id)
    except SalesOrder.DoesNotExist:
        raise ResourceNotFoundException(f'Sales Order with id {so_id} not found.')

    if so.status not in [SalesOrderStatus.PENDING, SalesOrderStatus.CONFIRMED]:
        raise InvalidOperationException(
            f'Only PENDING or CONFIRMED orders can be cancelled. Current status: {so.status}'
        )

    with transaction.atomic():
        if so.status == SalesOrderStatus.CONFIRMED:
            # Release reserved inventory
            for item in so.items.all():
                try:
                    inv = Inventory.objects.select_for_update().get(
                        product_id=item.product_id, warehouse_id=so.warehouse_id
                    )
                    inv.quantity_available += item.quantity
                    inv.quantity_reserved -= item.quantity
                    inv.save(update_fields=['quantity_available', 'quantity_reserved', 'last_updated_at'])
                except Inventory.DoesNotExist:
                    pass

        so.status = SalesOrderStatus.CANCELLED
        if reason:
            so.notes = f'{so.notes}\nCancelled: {reason}' if so.notes else f'Cancelled: {reason}'
        so.save(update_fields=['status', 'notes'])

    from .tasks import process_sales_order_cancelled_event
    process_sales_order_cancelled_event.delay(order_id=so_id)

    return so
